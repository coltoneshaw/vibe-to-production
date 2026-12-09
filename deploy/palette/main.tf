terraform {
  required_providers {
    spectrocloud = { source = "spectrocloud/spectrocloud", version = "0.30.8" }
  }
}

provider "spectrocloud" {
  ignore_insecure_tls_error = true
  project_name              = "Default"
}

variable "cluster_name" { default = "base-appliance" }
variable "deploy_version" { default = "1.0.0" }

locals {
  versions = {
    "1.0.0" = { show_at_risk = "false" }
    "1.1.0" = { show_at_risk = "true" }
  }
}

resource "spectrocloud_cluster_profile" "fleet" {
  for_each    = local.versions
  name        = "fleet-readiness"
  description = "Fleet readiness dashboard: Postgres plus the app, built to the AGENTS.md production standard"
  version     = each.key
  cloud       = "all"
  type        = "add-on"

  profile_variables {
    variable {
      name          = "db_password"
      display_name  = "Database password"
      format        = "string"
      is_sensitive  = true
      required      = true
      default_value = "Password123!!!"
    }
    variable {
      name          = "app_version"
      display_name  = "Dashboard image version"
      format        = "string"
      required      = true
      default_value = each.key
    }
    variable {
      name          = "show_at_risk"
      display_name  = "Show at-risk banner"
      format        = "boolean"
      required      = true
      default_value = each.value.show_at_risk
    }
  }

  pack {
    name = "postgres"
    type = "manifest"
    tag  = "1.0.0"
    manifest {
      name    = "postgres"
      content = file("${path.module}/../postgres.yaml")
    }
  }

  pack {
    name = "fleet-dashboard"
    type = "manifest"
    tag  = each.key
    manifest {
      name    = "fleet-dashboard"
      content = file("${path.module}/../fleet-dashboard.yaml")
    }
  }
}

data "spectrocloud_cluster" "target" {
  name = var.cluster_name
}

resource "spectrocloud_addon_deployment" "fleet" {
  cluster_uid = data.spectrocloud_cluster.target.id
  cluster_profile {
    id = spectrocloud_cluster_profile.fleet[var.deploy_version].id
  }
}
