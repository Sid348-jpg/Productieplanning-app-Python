NAME:          Rules - Push notifications (ntfy)
BELONGS TO:    Skills/push-notifications.md

RULES:
- A push notification is only sent where the app also sends an email
  (skipped steps, weekly maintenance orange and red), at the same
  moment and as often as the email: never more often.
- While trying it out the notification goes next to the email, not
  instead of it. Switching off the email is a separate decision of the
  user.
- On the public server ntfy.sh anyone who knows the channel name can
  read the messages. The channel name must therefore be long and hard
  to guess (letters, digits, - and _, at most 64), and is only in the
  secrets, never in code, tests or documentation. The messages contain
  no finance data.
- Weekly maintenance red: priority urgent; orange and skipped steps:
  priority normal.
- If at least one of email, SMS or push notification arrived, the
  message counts as sent (the ones that arrived are not sent again);
  the errors of the others are shown or logged. If none arrived, it is
  tried again the next time.
- Missing settings are not an error: then simply no notification.
