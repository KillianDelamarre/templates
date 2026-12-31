# Checks the plan with a stand-in for Hetzner, so it needs no account and creates nothing.
mock_provider "hcloud" {
  mock_resource "hcloud_firewall" {
    defaults = { id = "1" }
  }
  mock_resource "hcloud_ssh_key" {
    defaults = { id = "2" }
  }
}

variables {
  ssh_public_key = "tests/key.pub"
}

run "only_web_and_ssh_are_open" {
  command = plan

  assert {
    condition     = toset([for rule in hcloud_firewall.web.rule : rule.port]) == toset(["22", "80", "443"])
    error_message = "Only ports 22, 80 and 443 should be open."
  }
}

run "the_data_is_protected" {
  command = plan

  assert {
    condition     = hcloud_server.app.backups && hcloud_server.app.delete_protection && hcloud_server.app.rebuild_protection
    error_message = "The server holds the database, so it needs backups and protection."
  }
}

run "ssh_can_be_limited" {
  command = plan
  variables {
    ssh_from = ["203.0.113.7/32"]
  }

  assert {
    condition     = one([for rule in hcloud_firewall.web.rule : rule.source_ips if rule.port == "22"]) == toset(["203.0.113.7/32"])
    error_message = "SSH should only be open to the given address."
  }
}

run "addresses_need_a_size" {
  command = plan
  variables {
    ssh_from = ["203.0.113.7"]
  }
  expect_failures = [var.ssh_from]
}
