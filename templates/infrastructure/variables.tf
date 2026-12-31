# Set your own values in terraform.tfvars. See terraform.tfvars.example.

variable "name" {
  description = "Name of the server, and of what belongs to it."
  type        = string
  default     = "my-app"
}

variable "ssh_public_key" {
  description = "Your public SSH key. Only its owner can log in to the server."
  type        = string
  default     = "~/.ssh/id_ed25519.pub"
}

variable "ssh_from" {
  description = "Addresses that may reach SSH, such as [\"203.0.113.7/32\"]. Everyone, by default."
  type        = list(string)
  default     = ["0.0.0.0/0", "::/0"]

  validation {
    condition     = alltrue([for address in var.ssh_from : can(cidrhost(address, 0))])
    error_message = "Write each address with its size, such as 203.0.113.7/32."
  }
}

variable "server_type" {
  description = "Size of the server. Prices: https://www.hetzner.com/cloud"
  type        = string
  default     = "cx23"
}

variable "location" {
  description = "Where the server is, such as nbg1 (Germany), hel1 (Finland) or ash (US East)."
  type        = string
  default     = "nbg1"
}
