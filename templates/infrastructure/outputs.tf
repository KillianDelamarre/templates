output "ip" {
  description = "Point your domain's A record here."
  value       = hcloud_server.app.ipv4_address
}
