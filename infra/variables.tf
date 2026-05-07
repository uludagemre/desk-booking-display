variable "project_name" {
  description = "Short project name used in resource naming (no spaces, lowercase)"
  type        = string
  default     = "deskbooking"
}

variable "environment" {
  description = "Deployment environment (dev, staging, prod)"
  type        = string
  default     = "dev"
}

variable "location" {
  description = "Azure region"
  type        = string
  default     = "westeurope"
}

variable "booking_tool_url" {
  description = "Base URL of the desk booking tool to scrape"
  type        = string
}
