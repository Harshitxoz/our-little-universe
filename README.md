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
- Cover photo defaults to the supplied default cover.
- Together / Funny / Special Moments / Cute & Random / Trips & Places.
- Data-driven timeline from 2021 onward (years are derived from each photo's real
  `year` field, with a safe fallback to `photo_date` / `created_at` for older documents).
- Per-year journey pages (`/timeline/<year>`).
- Add photos with title, caption, category, date and year.
- Drag-and-drop upload with a live preview.
- Delete photo from every gallery/timeline/search card.
- Favorite / unfavorite memories (per-member, stored in a dedicated `favorites` collection).
- MongoDB GridFS stores actual images.
- Photo URLs require authentication.
- Responsive layout for laptop, tablet and phone (hamburger menu + slide-in drawer on mobile).
- Soft sunflower / warm-cream aesthetic with a full dark mode (saved to `localStorage`).
- Floating petals, glowing particles, gentle hover + reveal transitions.
- Search memories + a quick client-side gallery filter.
- Full-screen photo viewer/lightbox with next/prev, counter, date, category and favorite.
- Owner management screen for invites and cover.
- Pages: Home, Gallery (All + per category + per year), Our Journey, Year chapters,
  Add Photo, My Favorites, About Us, Settings, private login/join, and a themed 404.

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
2. Open `Invite Members` (owner profile menu → Manage Access).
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
- `favorites` (member photo favourites)
- `fs.files`
- `fs.chunks`

## Important security notes

- Never commit `.env`.
- Use a long random SECRET_KEY.
- Use a strong MongoDB database password.
- In MongoDB Atlas Network Access, allow only the IPs you need while developing.
- For public deployment, use HTTPS.
- For production, turn Flask debug mode off.
