# Cloud-Based Task Management System

A task manager (create, view, edit, complete, delete) built to demonstrate Google Cloud skills.

- **Frontend:** HTML5, CSS3, vanilla JavaScript (responsive)
- **Backend:** Python 3 + Flask REST API, served by Gunicorn
- **Database:** Google Cloud Firestore (Native mode)
- **Hosting:** Google Cloud Run (container built by Cloud Build)

## Folder structure

```
cloud-task-manager/
├── app.py               # Flask app + REST API + Firestore logic
├── requirements.txt     # Python dependencies
├── Dockerfile           # Container definition for Cloud Run
├── .dockerignore  .gitignore
├── README.md
├── templates/index.html # Page markup
├── static/style.css     # Styling
├── static/app.js        # Frontend logic (calls the REST API)
└── tests/test_app.py    # Offline API tests (in-memory fake DB)
```

## How it works

```
Browser (HTML/CSS/JS) --REST/JSON--> Flask on Cloud Run --> Firestore
```

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/tasks` | List all tasks (newest first) |
| POST | `/api/tasks` | Create a task `{title, description}` |
| PUT | `/api/tasks/<id>` | Update title, description and/or `completed` |
| DELETE | `/api/tasks/<id>` | Delete a task |
| GET | `/health` | Health check |

Each Firestore document in the `tasks` collection holds: `title`, `description`, `completed`, `created_at`.

## Google Cloud services used

| Service | Why it is used |
|---|---|
| **Cloud Firestore** | Serverless NoSQL database; stores tasks permanently. Free tier available. |
| **Cloud Run** | Runs the Docker container, gives an HTTPS URL, scales to zero when idle (no cost when unused). |
| **Cloud Build** | Builds the container image from source during `gcloud run deploy --source .`. |
| **Artifact Registry** | Stores the built container image (created automatically). |
| **IAM / Service Account** | A dedicated service account with only the Firestore role, so no keys or passwords are stored in code. |

## Part 1 - Run locally

Prerequisites: Python 3.10+, [Google Cloud CLI](https://cloud.google.com/sdk/docs/install), a Google account with billing enabled (free tier is enough).

Complete **Part 2 (steps 1-4)** first, because the local app talks to the real Firestore.

```bash
cd cloud-task-manager
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

gcloud auth application-default login      # credentials for local development
export GOOGLE_CLOUD_PROJECT=YOUR_PROJECT_ID   # Windows PowerShell: $env:GOOGLE_CLOUD_PROJECT="YOUR_PROJECT_ID"

python app.py
```

Open http://localhost:8080.

Offline logic tests (no cloud needed): `python -m unittest discover tests`

## Part 2 - Google Cloud setup

**1. Create the project.** Use the console (https://console.cloud.google.com, project picker > New Project) or the CLI:

```bash
gcloud auth login
export PROJECT_ID=my-task-manager-12345     # must be globally unique
gcloud projects create $PROJECT_ID --name="Task Manager"
gcloud config set project $PROJECT_ID
```

**2. Link billing** (required even for free-tier use): Console > Billing > link a billing account to the project, or `gcloud billing projects link $PROJECT_ID --billing-account=BILLING_ACCOUNT_ID` (find the ID with `gcloud billing accounts list`).

**3. Enable the APIs:**

```bash
gcloud services enable run.googleapis.com firestore.googleapis.com \
  cloudbuild.googleapis.com artifactregistry.googleapis.com
```

**4. Create the Firestore database (Native mode):**

```bash
export REGION=asia-south1      # Mumbai; choose a region near you
gcloud firestore databases create --location=$REGION --type=firestore-native
```

The location cannot be changed later. Verify in Console > Firestore.

**5. Create a service account with minimal permissions (secure credentials).** Cloud Run uses this identity automatically, so no JSON key file is ever created or committed.

```bash
gcloud iam service-accounts create task-manager-sa --display-name="Task Manager Cloud Run"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:task-manager-sa@$PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/datastore.user"
```

(`roles/datastore.user` is the Firestore read/write role.)

**6. Deploy to Cloud Run** (run from the project folder):

```bash
gcloud run deploy task-manager \
  --source . \
  --region $REGION \
  --service-account task-manager-sa@$PROJECT_ID.iam.gserviceaccount.com \
  --allow-unauthenticated \
  --max-instances 2
```

If asked to create an Artifact Registry repository, answer `Y`. The first build takes a few minutes. `--allow-unauthenticated` makes the demo public; `--max-instances 2` caps cost.

**7. Get the live URL:**

```bash
gcloud run services describe task-manager --region $REGION --format="value(status.url)"
```

It looks like `https://task-manager-xxxxxxxx-el.a.run.app`. It is also printed at the end of the deploy command and shown in Console > Cloud Run.

**8. Verify the deployment:**

```bash
URL=$(gcloud run services describe task-manager --region $REGION --format="value(status.url)")
curl $URL/health                      # {"status":"ok"}
curl $URL/api/tasks                   # []
curl -X POST $URL/api/tasks -H "Content-Type: application/json" \
  -d '{"title":"Test from curl","description":"Hello Cloud Run"}'
```

Then open the URL, add a task, and check it appears in Console > Firestore > `tasks` collection. Logs: Console > Cloud Run > task-manager > Logs.

To redeploy after code changes, re-run the same `gcloud run deploy` command.

## Part 3 - Feature test checklist

| # | Test | Expected result |
|---|---|---|
| 1 | Open the app | Page loads, header and form are shown |
| 2 | Add task with title + description | Green "Task added successfully", task appears in list |
| 3 | Submit with empty title | Red error "Please enter a title." |
| 4 | Refresh the page | Task is still there (stored in Firestore) |
| 5 | Click **Mark done** | Task struck through, badge "Completed" |
| 6 | Click **Mark pending** | Returns to "Pending" |
| 7 | Click **Edit**, change text, **Save Changes** | Task updated, success message |
| 8 | Click **Edit** then **Cancel edit** | Form resets, no change saved |
| 9 | Click **Delete** and confirm | Task removed, success message |
| 10 | Use the All / Pending / Completed filters | List filters correctly |
| 11 | Resize the browser to phone width | Layout stacks and stays usable |
| 12 | Stop the backend, then add a task (local only) | Red error message is shown |
| 13 | Open Firestore console | Documents match what the UI shows |

## Part 4 - Upload to GitHub

```bash
cd cloud-task-manager
git init
git add .
git commit -m "Cloud-based task manager with Flask, Firestore and Cloud Run"
git branch -M main
```

Create an empty repository on https://github.com/new (no README, no .gitignore), then:

```bash
git remote add origin https://github.com/YOUR_USERNAME/cloud-task-manager.git
git push -u origin main
```

`.gitignore` already excludes virtual environments and key files. Never commit credentials. In your repo description add the live URL only if the service is actually running.

## Part 5 - Stop or delete resources to avoid charges

Cloud Run (scale-to-zero) and Firestore have free tiers, but clean up when the demo is no longer needed.

**Recommended: set a budget alert first** (Console > Billing > Budgets & alerts > Create budget, e.g. 1 USD).

**Option A - Delete only the app (keeps the project):**

```bash
gcloud run services delete task-manager --region $REGION

# Remove stored container images
gcloud artifacts repositories delete cloud-run-source-deploy --location=$REGION

# Delete the database (permanently removes all tasks)
gcloud firestore databases delete --database="(default)"
```

**Option B - Delete everything by deleting the project (simplest, safest):**

```bash
gcloud projects delete $PROJECT_ID
```

The project is scheduled for deletion and can be restored for about 30 days.

Check Console > Billing afterward to confirm no active resources remain.

## Troubleshooting

| Problem | Fix |
|---|---|
| `DefaultCredentialsError` locally | Run `gcloud auth application-default login` and set `GOOGLE_CLOUD_PROJECT` |
| `Cloud Firestore API has not been used` | Run the `gcloud services enable` command (step 3) |
| `The database (default) does not exist` | Create it (step 4) |
| `403 Missing or insufficient permissions` on Cloud Run | Check step 5 role binding and the `--service-account` flag |
| Build fails | `gcloud builds list` then view the log in Console > Cloud Build |
| Page loads but tasks fail | Check Cloud Run logs for the Python error |

## Interview talking points

- Why Firestore: serverless, no servers to manage, pay-per-use, automatic scaling.
- Why Cloud Run: containers without managing infrastructure, scale to zero, HTTPS built in.
- Security: dedicated service account with least privilege (`roles/datastore.user`); no keys in code; input validation on the server; `textContent` in the UI prevents XSS.
- REST design: proper verbs and HTTP status codes (201, 400, 404, 500).
- Possible next steps: authentication (Firebase Auth / IAP), per-user tasks, CI/CD with Cloud Build triggers, Terraform.
