# Community Event Guestbook

SYST31472 Assignment 1. A dynamic guestbook web app deployed on AWS.

Visitors leave a name and a message. Each message is stored in Amazon S3 as its own JSON object, and the page is rebuilt from S3 on every request.

**Team:** Abdllah Abbara (application), Bilal [LastName] (infrastructure)

## Architecture

- **VPC** with a public subnet and a private subnet, an Internet Gateway, and route tables
- **EC2 web server** in the public subnet: Apache on port 80 passes requests to gunicorn on `127.0.0.1:8000`, which runs the Flask app
- **S3 bucket** (private, Block Public Access on) that stores messages under `entries/`
- **IAM role** (`LabInstanceProfile`) gives the server access to S3, so there are no access keys in the code
- **Private EC2 instance** reachable only through the web server, which acts as a bastion host

## Files

| File | Purpose |
| --- | --- |
| `config.py` | Bucket name, region and key prefix |
| `s3.py` | S3 access: `save_entry()` and `list_entries()` |
| `app.py` | Flask routes: `GET /` shows the guestbook, `POST /sign` saves a message |
| `templates/index.html` | Jinja template for the page |
| `static/style.css` | Page styles |
| `requirements.txt` | Python packages: Flask, boto3, gunicorn |

## How it uses S3

- `put_object` writes each message as `entries/<timestamp>-<random id>.json`
- `list_objects_v2` lists all messages under `entries/`
- `get_object` reads each message back to build the page

One object per message means two visitors posting at the same time can never overwrite each other.

## Run locally

Requires AWS credentials in `~/.aws/credentials` and a bucket you can access set in `config.py`.

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
flask --app app run
```

Then open `http://127.0.0.1:5000`.

## Deploy on EC2 (Amazon Linux 2023)

The instance needs `LabInstanceProfile` attached and HTTP 80 open in its security group.

```bash
sudo dnf install -y httpd
sudo mkdir -p /opt/guestbook
sudo chown ec2-user:ec2-user /opt/guestbook
```

Copy the app files into `/opt/guestbook` (for example with `scp`), then:

```bash
cd /opt/guestbook
python3 -m venv venv
venv/bin/pip install -r requirements.txt
```

Create `/etc/systemd/system/guestbook.service`:

```ini
[Unit]
Description=Guestbook Flask app
After=network.target

[Service]
User=ec2-user
WorkingDirectory=/opt/guestbook
ExecStart=/opt/guestbook/venv/bin/gunicorn -b 127.0.0.1:8000 app:app
Restart=always

[Install]
WantedBy=multi-user.target
```

Create `/etc/httpd/conf.d/guestbook.conf`:

```apache
ProxyPass / http://127.0.0.1:8000/
ProxyPassReverse / http://127.0.0.1:8000/
```

Start both:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now guestbook httpd
```

## Security

- No access keys in the code or the repo; boto3 uses the instance's IAM role
- The S3 bucket is private and objects are not publicly readable
- Jinja escapes all user input, so visitors cannot inject HTML or scripts
- Input is validated on the server: no empty fields, name up to 50 characters, message up to 500
- gunicorn listens only on `127.0.0.1`, so the app is reachable only through Apache