NAME:          Rules - Text messages (SMS)
BELONGS TO:    Skills/sms.md

RULES:
- An SMS is only sent where the app also sends an email (skipped steps,
  weekly maintenance orange and red), at the same moment and as often
  as the email: never more often.
- While trying it out the SMS goes next to the email, not instead of
  it. Switching off the email is a separate decision of the user.
- Always exactly one SMS (at most 160 characters, normal SMS character
  set) per message, so it never costs more than one SMS per recipient.
- Recipients only from the secrets (SMS_ONTVANGERS_OVERGESLAGEN and
  SMS_ONTVANGERS_ONDERHOUD); the product token only in the secrets,
  never in code, tests or documentation.
- Phone numbers without country code are Dutch (06... -> 0031 6...).
- If the email or the SMS arrived, the message counts as sent (the one
  that arrived is not sent again); the error of the other is shown or
  logged. If neither arrived, it is tried again the next time.
- Missing SMS settings are not an error: then simply no SMS is sent.
