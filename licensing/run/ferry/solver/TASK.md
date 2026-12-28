Night Ferry · fictional regression

Run python3 -B crossing.py. The reported export lands four pixels short.
Repair landing() so the ferry first reaches the pier on tick 60 without
overlap. Preserve the art, scene, replay, arrival time and return voyage.
