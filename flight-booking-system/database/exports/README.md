# Exported MongoDB Data

Run this command after registering users or confirming bookings:

```powershell
cd C:\Users\samar\OneDrive\Desktop\DBMS\flight-booking-system\backend
.venv\Scripts\activate
python export_data.py
```

It creates JSON files here:

- `users.json`
- `bookings.json`
- `flights_sample.json`

These files are only exports for lecture/demo viewing in VS Code. The real data is stored in MongoDB.
