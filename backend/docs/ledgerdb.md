# Ledger.db

The *Atlas Daemon* will send data to the *Ledger*. The ledger is the source of truth for the 
Atlas Daemon. The ledger source file will forward its data to ledger.db.

The backend needs to get data from the atlas daemon through ledger.db.
There are two ways: Live socket and historical queries.

The Daemon will send data via a websocket to the backend.
We need to setup a websocket listener to collect this data.
It then routes it however to Tanstack etc. Carson figuring this out.


Currently, Sakif, Aaron, Teerark, Paris, Kieran working on backend
