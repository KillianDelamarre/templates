# One server that runs your app in Docker. deploy.sh puts the app on it.
terraform {
  required_version = ">= 1.9"
  required_providers {
    hcloud = {
      source  = "hetznercloud/hcloud"
      version = "~> 1.72"
    }
  }
}

# Reads the token from the HCLOUD_TOKEN environment variable.
provider "hcloud" {}

resource "hcloud_ssh_key" "admin" {
  name       = var.name
  public_key = trimspace(file(pathexpand(var.ssh_public_key)))
}

resource "hcloud_firewall" "web" {
  name = var.name

  rule {
    description = "Websites"
    direction   = "in"
    protocol    = "tcp"
    port        = "80"
    source_ips  = local.everyone
  }
  rule {
    description = "Secure websites"
    direction   = "in"
    protocol    = "tcp"
    port        = "443"
    source_ips  = local.everyone
  }
  rule {
    description = "SSH, for deploying"
    direction   = "in"
    protocol    = "tcp"
    port        = "22"
    source_ips  = var.ssh_from
  }
  # Everything else coming in is blocked.
}

resource "hcloud_server" "app" {
  name         = var.name
  server_type  = var.server_type
  location     = var.location
  image        = "ubuntu-24.04"
  ssh_keys     = [hcloud_ssh_key.admin.id]
  firewall_ids = [hcloud_firewall.web.id]
  user_data    = file("${path.module}/server/setup.yaml")

  # A daily copy of the whole disk, kept for a week. Adds 20% to the price.
  backups = true

  # The database lives on this server, so replacing it would delete your data. These stop that.
  delete_protection  = true
  rebuild_protection = true
  lifecycle {
    prevent_destroy = true
    # They only matter when a server is created. Changing them later would replace it.
    ignore_changes = [user_data, image, ssh_keys]
  }
}

locals {
  everyone = ["0.0.0.0/0", "::/0"]
}
