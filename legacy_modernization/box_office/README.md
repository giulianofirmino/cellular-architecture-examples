# Modernized box office (LeMoM)

Example from the Legacy Modernization Method chapter: the COBOL/DB2 box office remodeled in Signal-Driven.

- `bfmf_routes.py`: the routes of box-office-sales-bfmf and the signal each one emits.
- `sagas.py`: the sale, cancellation and scheduling sagas, with their steps and compensations.
- `vas.py`: the Sales Lookup and Showtime Occupancy VASs, built from the events.
- `tests.py`: runs the sagas in memory (`python -m legacy_modernization.box_office.tests`).

The signals travel through the same Signal Stream as `signal_driven`; here, so that the example runs on its own,
an in-memory bus delivers each signal to whoever declared interest in it.
