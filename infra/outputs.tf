output "frontend_url" {
  value = azurerm_static_web_app.frontend.default_host_name
}

output "api_url" {
  value = azurerm_linux_function_app.api.default_hostname
}

output "acr_login_server" {
  value = azurerm_container_registry.acr.login_server
}

output "key_vault_uri" {
  value = azurerm_key_vault.kv.vault_uri
}
