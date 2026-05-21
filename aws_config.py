# ============================================================
#   AWS CONFIGURATION — PASTE YOUR DETAILS HERE
# ============================================================
# Step 1: Go to AWS Console → IAM → Users → Security Credentials
# Step 2: Create Access Key and paste below
# Step 3: Fill in your S3 bucket names and RDS details

AWS_ACCESS_KEY_ID     = "PASTE_YOUR_ACCESS_KEY_HERE"
AWS_SECRET_ACCESS_KEY = "PASTE_YOUR_SECRET_KEY_HERE"
AWS_REGION            = "ap-south-1"          # Change if needed (Mumbai = ap-south-1)

# ── S3 Buckets ──────────────────────────────────────────────
# Create 3 buckets in S3 console and paste names below
S3_RESUME_BUCKET  = "placement-resumes-YOUR-NAME"    # e.g. placement-resumes-nitesh
S3_NOTES_BUCKET   = "placement-notes-YOUR-NAME"
S3_BACKUP_BUCKET  = "placement-backups-YOUR-NAME"

# ── RDS / MySQL Database ─────────────────────────────────────
# Option A: AWS RDS — fill RDS endpoint from RDS console
# Option B: Local MySQL — use 127.0.0.1
DB_HOST     = "127.0.0.1"          # Replace with RDS endpoint if using RDS
DB_PORT     = 3306
DB_NAME     = "placement_portal"
DB_USER     = "admin"
DB_PASSWORD = "PASTE_DB_PASSWORD_HERE"

# ── App Secret ───────────────────────────────────────────────
# Any random string — used to secure sessions
SECRET_KEY  = "change-this-to-any-random-string-abc123"

# ── Admin Credentials ────────────────────────────────────────
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin@123"       # Change before demo!

# ============================================================
#   DO NOT SHARE THIS FILE — contains sensitive credentials
# ============================================================
