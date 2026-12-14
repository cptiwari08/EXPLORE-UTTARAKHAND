variable "project" { type = string; default = "explore-uttarakhand" }
variable "location" { type = string; default = "Central India" }
variable "db_admin" { type = string; default = "exploreadmin" }
variable "db_password" { type = string; sensitive = true }
variable "db_sku" { type = string; default = "B_Standard_B1ms" }
