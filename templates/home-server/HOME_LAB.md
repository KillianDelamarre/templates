# Build your own home server

From an empty computer to your own films, photos, passwords, code and AI at home, without an account at a big company. Do one
part per weekend if you like: each works by itself. You type commands in a terminal, and replace the words in `CAPITALS`.

## 1. Choose the hardware

| Part | What to get |
|---|---|
| **Server** | Any PC from the last 8 years or so with 16 GB of memory. An Intel processor with built-in graphics is ideal: it converts video while using little power. Used office PCs are cheap and work well |
| **System disk** | An SSD of 500 GB or more. Programs and databases live here |
| **Storage** | Two hard disks of the same size, made for NAS use ("CMR", not "SMR"). You get the space of one, and lose nothing when one dies |
| **Backup** | A USB disk, and later a second one that's kept somewhere else |
| **AI** (optional) | A separate computer: a PC with a graphics card, or a Mac with lots of memory. Memory on the card decides which models fit. It's the expensive part, so start without |

Check that the case holds your disks. If you already own a NAS (Synology, QNAP, TrueNAS), keep it: see step 3.
Connect the server with a cable, not Wi-Fi. A small battery (UPS) protects it from power cuts.

## 2. Install Debian

Debian is free, run by volunteers, and changes little. Put [the installer](https://www.debian.org/download) on a USB stick with
[balenaEtcher](https://etcher.balena.io), start the server from it, and:

- leave the root password empty, so that your own account can use `sudo`
- install on the SSD only
- when asked what to install, choose only "SSH server" and "standard system utilities"

In your router, give the server a fixed address (called "DHCP reservation" or "static lease"). From here on, use your own
computer:

```sh
ssh-keygen -t ed25519            # once, if you've never made a key
ssh-copy-id YOU@SERVER_ADDRESS
ssh YOU@SERVER_ADDRESS
```

## 3. Set up the storage

**Two disks.** ZFS keeps the same data on both, repairs damage by itself, and can bring back deleted files.

```sh
echo 'deb http://deb.debian.org/debian trixie contrib' | sudo tee /etc/apt/sources.list.d/contrib.list
sudo apt update && sudo apt install linux-headers-amd64 zfs-dkms zfsutils-linux zfs-auto-snapshot
ls -l /dev/disk/by-id/ | grep -v part       # find your two disks, by their serial number
```

**The next command erases both disks.** Check the names twice.

```sh
sudo zpool create -o ashift=12 -O mountpoint=/srv/storage -O compression=lz4 -O atime=off -O xattr=sa \
  -O acltype=posixacl storage mirror /dev/disk/by-id/FIRST_DISK /dev/disk/by-id/SECOND_DISK
zpool status                                # should say ONLINE
```

To add space later, add two more disks: `sudo zpool add storage mirror /dev/disk/by-id/THIRD /dev/disk/by-id/FOURTH`.
Deleted files stay in `/srv/storage/.zfs/snapshot` for a while.

**One disk, or just trying it out.** Skip this step.

**A separate NAS.** Share a folder from it over NFS, allowing root access from the server ("no root squash"). Then
`sudo apt install nfs-common`, add this line to `/etc/fstab`, and run `sudo mount -a`:

```
NAS_ADDRESS:/PATH/ON/NAS  /srv/storage  nfs  defaults,_netdev  0  0
```

## 4. Install the services

Copy this folder to the server (with `git clone` or `scp -r`). Inside it:

```sh
sudo ./setup.sh        # installs Docker, shared folders, a firewall, updates, backups and alerts
sudo nano .env         # look at your settings, and choose what to run
sudo ./start.sh
```

**Now write `RESTIC_PASSWORD` from `.env` on paper.** Your backups can't be opened without it.

Start with `dns,passwords,files`. Once you're used to it, add names to `COMPOSE_PROFILES` and run `start.sh` again.

## 5. Connect your devices

**Names.** In your router's DHCP settings, set the DNS server to the server's address, and nothing as a second one. Reconnect
your phone, then open `http://home.arpa`. Ads are now blocked on every device too. If the server is ever off, websites
won't open: set the router back to automatic until it's fixed.

**Certificate.** Your server makes its own certificates, so nobody else is involved, but each device has to trust it once.
Download it from the start page, then:

| Device | How |
|---|---|
| iPhone, iPad | Settings > General > VPN & Device Management > install. Then General > About > Certificate Trust Settings > turn it on |
| Mac | Open it in Keychain Access, double-click it, Trust > Always Trust |
| Android | Search the settings for "CA certificate", and install it |
| Windows | Double-click > Install Certificate > Local Machine > Trusted Root Certification Authorities |
| Firefox | Settings > Certificates > View > Authorities > Import |

Only do this for your own household: whoever controls the server could pretend to be any website to these devices.
Some TVs and apps don't accept certificates like this.

## 6. Set up each service

Do this right after turning one on, because in most of them the first visitor becomes the administrator.
`ADMIN_USER` and `ADMIN_PASSWORD` in `.env` log in to the ones marked *.

| Service | First steps |
|---|---|
| **Shared folders** | On a Mac: Finder > Go > Connect to Server > `smb://SERVER_ADDRESS`. On Windows: `\\SERVER_ADDRESS` in Explorer. Copy your films to `media` |
| **Movies** (`media`) | Open it, make an account, and add `/media/movies` and `/media/shows` as libraries. Name files like `Film (1999)/Film (1999).mkv`. Then install the Jellyfin app on your TV |
| **Photos** (`photos`) | Make an account, then in the Immich app enter `https://photos.home.arpa` and turn on backup |
| **Files** * (`files`) | Install [Syncthing](https://syncthing.net) on your computer, connect the two by their IDs, and share folders under `/files` |
| **Passwords** (`passwords`) | Make an account. In the Bitwarden app, choose "Self-hosted" and enter `https://passwords.home.arpa`. Import from your old one |
| **Code** * (`code`) | See step 10 |

When everyone has an account, set `SIGNUPS=no` in `.env` and run `start.sh`.

**Smooth video.** With an Intel or AMD graphics chip, set `GPU=intel` or `GPU=amd`, run `start.sh`, then in Jellyfin choose
Dashboard > Playback > Transcoding > QSV (Intel) or VAAPI (AMD). For NVIDIA, first install its driver and the
[container toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html).

## 7. Run your own AI

Add `ai` for the chat page. The models run in one of two places:

- **On the server:** add `models` too. Without a graphics card, only small models are usable.
- **On another computer:** install [Ollama](https://ollama.com) there, and make it listen to the network and read more at once.
  On Linux, run `sudo systemctl edit ollama`, add these lines, then `sudo systemctl restart ollama`:

  ```ini
  [Service]
  Environment="OLLAMA_HOST=0.0.0.0:11434"
  Environment="OLLAMA_CONTEXT_LENGTH=64000"
  ```

  Ollama has no password, so let only the server in: `sudo ufw allow from SERVER_ADDRESS to any port 11434`, then allow SSH
  and run `sudo ufw enable`. On the server, set `OLLAMA_URL=http://ITS_ADDRESS:11434`.

Download models in the chat page's admin settings. The first account you make there is the administrator.

**For coding,** point your tool at `https://ollama.home.arpa/v1`, with `AI_KEY` from `.env` as its API key. Tools made with Node
also need `NODE_EXTRA_CA_CERTS=/path/to/home-server.crt`. Any tool that works with a custom OpenAI address will do.

## 8. Back up, and prove it

Two mirrored disks aren't a backup: deleting a file, theft or fire takes both. Aim for three copies, on two kinds of
disk, with one outside your home.

1. Plug in the USB disk and find it with `lsblk -f`. If it's new, `sudo mkfs.ext4 /dev/NAME` prepares it, **erasing it**.
2. Add it to `/etc/fstab`, then run `sudo mkdir -p /mnt/backup && sudo mount -a`:
   `UUID=FROM_LSBLK  /mnt/backup  ext4  defaults,nofail  0  2`
3. Run `sudo ./backup.sh --init`, then `sudo ./backup.sh`. From now on it runs every night at 3:00.
4. **Outside your home:** add a second place to `BACKUP_TO`, such as `sftp:YOU@FRIENDS_SERVER:/backups/home`. It's encrypted, so
   your friend can't read it. Or swap two USB disks and keep one at work.
5. **Test it.** Bring back one file: `sudo ./restic.sh restore latest --target /tmp/test --include /srv/storage/files`. Once a
   year, try `restore.sh` on another computer.

Films aren't backed up unless you set `BACKUP_MEDIA=yes`, because of their size.

## 9. Get in from outside

Never open your services to the internet. Use the VPN: your phone connects home first, then everything works as if you were there.

1. In your router, forward **UDP port 51820** to the server. That's the only thing to open, ever.
2. Your home's address can change, so get a name that follows it. Many routers have this built in ("Dynamic DNS").
3. Set `VPN_ADDRESS` to that name, add `vpn` to `COMPOSE_PROFILES`, and run `start.sh`.
4. Open the VPN page, add a device, and scan the code with the [WireGuard](https://www.wireguard.com/install/) app.
5. Test it with your phone's Wi-Fi off.

If it doesn't connect, compare the address your router shows with the one a "what is my IP" site shows. If they differ, your
provider shares one address between customers. Ask them for a public one.

## 10. Move your code home

1. Turn on `code`, open it, and use + > New Migration to copy projects from GitHub, with their history.
2. Point your copy at it: `git remote set-url origin https://code.home.arpa/YOU/PROJECT.git`
3. Add `code-checks` to run each project's `.github/workflows` at home. Turn on Actions in the project's settings. Checks work; steps
   that publish to GitHub don't.
4. For projects you share, keep a public copy: Settings > Repository > Mirror Settings can send every change to GitHub.

## 11. Stay safe

- **Alerts:** set `ALERT_URL` to `https://ntfy.sh/SOME-LONG-RANDOM-NAME`, follow that name in the [ntfy](https://ntfy.sh) app, and test with
  `sudo ./health.sh --test`. You hear about failing or full disks, stopped services and missing backups. A server that's off
  can't warn you.
- **Updates:** Debian installs security updates by itself. Once a month, run `sudo ./backup.sh`, then `sudo ./start.sh --update`.
- **What protects you:** only the VPN is open, SSH needs your key, services are out of reach from outside, and backups are encrypted.
- **What doesn't:** the storage disks aren't encrypted, so a thief could read them. Cheap cameras and gadgets share your
  network: if your router has a guest network, put them there.

## 12. When something breaks

| Problem | Do this |
|---|---|
| A service doesn't open | `sudo docker compose ps`, then `sudo docker compose logs NAME` |
| Nothing opens by name | Try `http://SERVER_ADDRESS`. If that answers, the device isn't using your DNS |
| A disk failed | Replace it, then `sudo zpool replace storage OLD_DISK /dev/disk/by-id/NEW_DISK` |
| The server died | Install a new one with steps 2 to 4, then follow the top of `restore.sh` |

## What was tested

On a simulated Debian 13 computer: every service except AI, names, certificates, backups, a full restore, alerts, and a VPN
connection from another network. **Not tested:** the AI services, real disks and ZFS, graphics chips, phones and TVs, playing
a film, and a separate NAS or AI computer.
