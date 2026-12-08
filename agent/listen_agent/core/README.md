# core/  - the shared plumbing (Doc 04)

Event bus, event definitions (dataclasses), settings loading, the supervisor that restarts crashed threads,
and `com.py`, which switches Windows' COM on for a worker thread (actions and the audio mixer need it).
Every other module depends on core/; core/ depends on nothing.
