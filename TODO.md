# To do

## Daily reminder notifications

A gentle, optional "time to sit" notification once a day, at a time the user picks.

**What's needed**

- [ ] **Settings UI:** an on/off toggle and a time picker (for example on the About sheet or a small settings sheet). Off by default. Ask for notification permission only when the user turns it on, never on first load.
- [ ] **Push subscription:** in the page, call `registration.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey })` and send the subscription, the chosen time and the user's time zone to a backend.
- [ ] **A small backend:** GitHub Pages is static, so something else has to send the pushes on a schedule. Options:
  - a Cloudflare Worker with a Cron Trigger plus KV storage (free tier is enough);
  - a scheduled GitHub Action is possible but imprecise (it can run minutes late) and would need subscriptions stored somewhere private, not in the public repo.
  - Generate VAPID keys once and keep the private key in the backend's secrets.
- [ ] **Service worker:** handle `push` (show the notification with the Hushwater icon) and `notificationclick` (focus or open the app).
- [ ] **Skip days already done:** don't send if the user has already sat today. The page could tell the backend when a session finishes, or the reminder could simply say "if you haven't yet".
- [ ] **Unsubscribe:** turning the toggle off removes the subscription from the backend.

**Platform notes**

- iPhone and iPad: web push only works for sites **added to the Home Screen** (iOS/iPadOS 16.4+), not in a Safari tab. The settings UI should say so when it detects iOS Safari outside standalone mode.
- Android Chrome and desktop browsers support it in a normal tab.

**Privacy**

- Store only the push subscription, the reminder time and the time zone. No names or emails.
- Mention reminders in the About sheet, including how to turn them off.
