terraform {
  required_version = ">= 1.5.0"
  required_providers {
    azurerm = { source = "hashicorp/azurerm", version = "~> 4.0" }
    random = { source = "hashicorp/random", version = "~> 3.6" }
  }
}
provider "azurerm" { features {} }
resource "random_string" "suffix" { length = 6; upper = false; special = false }
locals { prefix = "${var.project}-${random_string.suffix.result}" }
resource "azurerm_resource_group" "rg" { name = "${local.prefix}-rg"; location = var.location }
resource "azurerm_container_registry" "acr" {
  name = replace("${local.prefix}acr", "-", "")
  resource_group_name = azurerm_resource_group.rg.name
  location = azurerm_resource_group.rg.location
  sku = "Basic"
  admin_enabled = false
}
resource "azurerm_log_analytics_workspace" "logs" {
  name = "${local.prefix}-logs"; location = azurerm_resource_group.rg.location
  resource_group_name = azurerm_resource_group.rg.name
  sku = "PerGB2018"; retention_in_days = 30
}
resource "azurerm_container_app_environment" "env" {
  name = "${local.prefix}-env"; location = azurerm_resource_group.rg.location
  resource_group_name = azurerm_resource_group.rg.name
  log_analytics_workspace_id = azurerm_log_analytics_workspace.logs.id
}
resource "azurerm_postgresql_flexible_server" "db" {
  name = "${local.prefix}-pg"
  resource_group_name = azurerm_resource_group.rg.name
  location = azurerm_resource_group.rg.location
  version = "16"
  administrator_login = var.db_admin
  administrator_password = var.db_password
  sku_name = var.db_sku
  storage_mb = 32768
  backup_retention_days = 7
  public_network_access_enabled = true
}
resource "azurerm_postgresql_flexible_server_database" "database" {
  name = "explore_uttarakhand"
  server_id = azurerm_postgresql_flexible_server.db.id
  collation = "en_US.utf8"
  charset = "UTF8"
}
resource "azurerm_postgresql_flexible_server_firewall_rule" "azure" {
  name = "AllowAzureServices"
  server_id = azurerm_postgresql_flexible_server.db.id
  start_ip_address = "0.0.0.0"
  end_ip_address = "0.0.0.0"
}
output "resource_group" { value = azurerm_resource_group.rg.name }
output "acr_login_server" { value = azurerm_container_registry.acr.login_server }
output "container_app_environment_id" { value = azurerm_container_app_environment.env.id }
output "postgres_fqdn" { value = azurerm_postgresql_flexible_server.db.fqdn }
output "postgres_database" { value = azurerm_postgresql_flexible_server_database.database.name }
