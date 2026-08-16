# Our Little Universe — Premium Private Gallery 🌻

A responsive private memory gallery built with Flask + MongoDB Atlas + MongoDB GridFS.

## What this version includes

- Exactly 3 account slots maximum:
  - 1 owner account
  - 2 invited members
- Only the owner can generate invite codes.
- Invite codes are random, single-use and stored in MongoDB.
- Owner can revoke unused invite codes.
- Owner can replace the cover photo.
- Cover photo defaults to the supplied boat photo.
- Together / Funny / Special Moments / Cute & Random / Trips & Places.
- Timeline from 2021 onward.
- Add photos with title, caption, category, date and year.
- Delete photo from every gallery/timeline/search card.
- MongoDB GridFS stores actual images.
- Photo URLs require authentication.
- Responsive layout for laptop, tablet and phone.
- Floating sunflower petals, glowing particles, animated blobs and soft transitions.
- Search memories.
- Full-screen photo viewer/lightbox.
- Owner management screen for invites and cover.

## First setup

### 1. Open the project

```powershell
cd "our little universe premium"
```

### 2. Create virtual environment

```powershell
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install

```powershell
pip install -r requirements.txt
```

### 4. Create `.env`

Copy `.env.example` to `.env`.

Put your MongoDB Atlas URI into `MONGO_URI`.

Set your owner username and password.

### 5. Start

```powershell
python app.py
```

Open:

http://127.0.0.1:5000

## Invite flow

1. Login as the owner.
2. Open `Manage Access`.
3. Click `Generate invite`.
4. Copy the generated code/link.
5. Send it privately to one person.
6. They open `/invite/CODE` and create their account.
7. The code becomes permanently used.
8. Repeat once for the third person.

There can never be more than 3 users.

## MongoDB collections

The application creates:

- `users`
- `photos`
- `invites`
- `settings`
- `fs.files`
- `fs.chunks`

## Important security notes

- Never commit `.env`.
- Use a long random SECRET_KEY.
- Use a strong MongoDB database password.
- In MongoDB Atlas Network Access, allow only the IPs you need while developing.
- For public deployment, use HTTPS.
- For production, turn Flask debug mode off.

## Cover

The supplied photo is included as:

`static/images/default-cover.png`

The owner can replace it from `Manage Cover`.

## UI redesign

The home page has been redesigned to closely match the supplied reference: a warm cream/yellow memory-journal aesthetic, full-width cover hero, sunflower/cat accents, rounded category cards, journey timeline, recent-memory strip, and a prominent Add New Memory button. Existing Flask routes, MongoDB/GridFS storage, authentication, cover management, gallery, timeline, search and delete functionality are preserved.
