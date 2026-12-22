# Privacy of the RSVP form

| Question | Answer |
|---|---|
| What is stored | guest code, attendance, number of companions, language, kin group, age group, household code, wishes |
| What is not stored | names, phone numbers, e-mail, names of companions, IP addresses |
| The organizer's own list | may hold names, gender, spouse and a mark for honoured guests. It is a file on the organizer's computer and is never sent anywhere; the guest form cannot set these columns |
| Where | one SQLite file on the organizer's computer |
| For how long | until 30 days after the event; expired events are deleted the next time the service uses the database |
| Delete earlier | `DELETE /admin/event/{event}` with the admin token |
| Who can read it | the organizer, with the admin token |

How it is protected:

- The personal link contains a token signed with HMAC-SHA256. It expires 7 days after the event.
- The token is never logged, because the access log is switched off.
- The guest pages accept 30 requests per minute from one address.
- The form has no scripts, fonts or images from other sites and works without JavaScript.
- "I would rather not sit with" is shown only to the organizer.

Limits: a person who gets hold of somebody's link can answer for them. The service is a local
prototype without HTTPS and must not be opened to the internet as it is.
