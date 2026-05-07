terraform {
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.100"
    }
  }
  backend "azurerm" {
    resource_group_name  = "rg-tfstate"
    storage_account_name = "sttfstatedeskbooking"
    container_name       = "tfstate"
    key                  = "desk-booking-display.tfstate"
  }
}

provider "azurerm" {
  features {}
}

resource "azurerm_resource_group" "main" {
  name     = "rg-${var.project_name}-${var.environment}"
  location = var.location
}

# Container Registry
resource "azurerm_container_registry" "acr" {
  name                = "acr${var.project_name}${var.environment}"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  sku                 = "Basic"
  admin_enabled       = false
}

# Key Vault
resource "azurerm_key_vault" "kv" {
  name                = "kv-${var.project_name}-${var.environment}"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  tenant_id           = data.azurerm_client_config.current.tenant_id
  sku_name            = "standard"

  access_policy {
    tenant_id = data.azurerm_client_config.current.tenant_id
    object_id = data.azurerm_client_config.current.object_id
    secret_permissions = ["Get", "Set", "List", "Delete"]
  }
}

# Storage Account (Table Storage for desk status)
resource "azurerm_storage_account" "main" {
  name                     = "st${var.project_name}${var.environment}"
  resource_group_name      = azurerm_resource_group.main.name
  location                 = azurerm_resource_group.main.location
  account_tier             = "Standard"
  account_replication_type = "LRS"
}

resource "azurerm_storage_table" "desk_status" {
  name                 = "DeskStatus"
  storage_account_name = azurerm_storage_account.main.name
}

# SignalR
resource "azurerm_signalr_service" "main" {
  name                = "signalr-${var.project_name}-${var.environment}"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  sku {
    name     = "Free_F1"
    capacity = 1
  }
  service_mode = "Serverless"
}

# Application Insights
resource "azurerm_application_insights" "main" {
  name                = "appi-${var.project_name}-${var.environment}"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  application_type    = "web"
}

# Azure Functions (backend API)
resource "azurerm_service_plan" "main" {
  name                = "asp-${var.project_name}-${var.environment}"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  os_type             = "Linux"
  sku_name            = "Y1"
}

resource "azurerm_linux_function_app" "api" {
  name                       = "func-${var.project_name}-${var.environment}"
  resource_group_name        = azurerm_resource_group.main.name
  location                   = azurerm_resource_group.main.location
  storage_account_name       = azurerm_storage_account.main.name
  storage_account_access_key = azurerm_storage_account.main.primary_access_key
  service_plan_id            = azurerm_service_plan.main.id

  identity {
    type = "SystemAssigned"
  }

  site_config {
    application_stack {
      python_version = "3.11"
    }
  }

  app_settings = {
    FUNCTIONS_WORKER_RUNTIME         = "python"
    TABLE_CONNECTION_STRING          = azurerm_storage_account.main.primary_connection_string
    SIGNALR_CONNECTION_STRING        = azurerm_signalr_service.main.primary_connection_string
    APPINSIGHTS_INSTRUMENTATIONKEY   = azurerm_application_insights.main.instrumentation_key
  }
}

# Container Instance (Selenium scraper)
resource "azurerm_container_group" "scraper" {
  name                = "aci-${var.project_name}-scraper-${var.environment}"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  ip_address_type     = "None"
  os_type             = "Linux"
  restart_policy      = "Always"

  identity {
    type = "SystemAssigned"
  }

  container {
    name   = "scraper"
    image  = "${azurerm_container_registry.acr.login_server}/scraper:latest"
    cpu    = "1"
    memory = "2"

    environment_variables = {
      BOOKING_TOOL_URL        = var.booking_tool_url
      POLL_INTERVAL_SECONDS   = "30"
      TABLE_CONNECTION_STRING = azurerm_storage_account.main.primary_connection_string
    }

    secure_environment_variables = {
      KEYVAULT_URL                    = azurerm_key_vault.kv.vault_uri
      APPINSIGHTS_CONNECTION_STRING   = azurerm_application_insights.main.connection_string
    }
  }

  image_registry_credential {
    server   = azurerm_container_registry.acr.login_server
    username = azurerm_container_registry.acr.admin_username
    password = azurerm_container_registry.acr.admin_password
  }
}

# Static Web App (frontend)
resource "azurerm_static_web_app" "frontend" {
  name                = "stapp-${var.project_name}-${var.environment}"
  resource_group_name = azurerm_resource_group.main.name
  location            = "westeurope"
  sku_tier            = "Free"
  sku_size            = "Free"
}

data "azurerm_client_config" "current" {}
