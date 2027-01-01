# Antipatterns

What the book shows to explain the problem, before the solution. They are not part of the applications and
should not be reused:

- `polling_payment.py`: asking from time to time, instead of receiving the callback.
- `n_plus_1.py`: one call per item, instead of a batch query.
- `chained_reservation.py`: false autonomy, each service calling the next.
