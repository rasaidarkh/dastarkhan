# RSVP service

Start: set `DASTARKHAN_SECRET` and `DASTARKHAN_ADMIN_TOKEN`, then `make api`.

| Request | Result |
|---|---|
| `GET /rsvp/{token}` | the form; 404 for a wrong or expired link |
| `POST /rsvp/{token}` | 200 and a confirmation, or 422 and the form with messages |
| `GET /admin/export/{event}` | answers as CSV in the format of `people.csv` |
| `DELETE /admin/event/{event}` | `{"deleted": 3}` |

The admin requests need the header `X-Admin-Token`; without it the answer is 403. More than 30
requests per minute to `/rsvp/` give 429.

```
python -m api.server invite toi 2027-06-01 G1 G2
curl -d "attending=yes&companions=1&language=kk&kin_group=friends&consent=yes" http://127.0.0.1:8000/rsvp/TOKEN
curl -H "X-Admin-Token: ADMIN" http://127.0.0.1:8000/admin/export/toi -o guests.csv
curl -X DELETE -H "X-Admin-Token: ADMIN" http://127.0.0.1:8000/admin/event/toi
```
