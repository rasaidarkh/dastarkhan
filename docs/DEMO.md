# Live demo, 2 minutes, Rassul Aidarkhanov

Before the talk: start both programs in PowerShell, open the two pages in tabs, press Solve once.

```
# first window: the guest form
$env:DASTARKHAN_SECRET = "demo"; $env:DASTARKHAN_ADMIN_TOKEN = "demo"
.venv\Scripts\python -m api.server invite toi 2027-06-01 G1     # open the printed link
.venv\Scripts\python -m api.server run

# second window: the organizer page, open http://localhost:8501
.venv\Scripts\python -m streamlit run app/streamlit_app.py
```

| Time | Do | Say |
|---|---|---|
| 0:00 | RSVP tab: choose Yes, Kazakh, Friends, tick the consent, Send | "Guests fill in a short form from a personal link. No app, no login." |
| 0:25 | Organizer tab: data "200 guests", Solve | "Two hundred guests, twenty-two tables. The answer takes about two seconds." |
| 0:50 | Point at Violations: 0, then at one table | "Colours are kin groups. No rule is broken." |
| 1:10 | Re-plan: type G0001, Enter, the same for G0002, G0003, G0004; leave 10%, press Re-plan | "Four people cancel on the day. We improve the plan and move only a few guests." |
| 1:40 | Point at People moved: 9, then scroll down to the dark rings | "Everybody else keeps the seat." |

Leave the seed at 1: then the numbers are always the same (objective 3884.3, after re-planning 3791.3, 9 people moved).

Do not press Compare with 200 guests during the talk: it takes about 12 seconds, and the exact solver finds no plan in 10 seconds.

If something fails: show `figures/demo_app.png` and `figures/demo_form.png` and tell the same story.
