# Timed attack rewards

The reward overlay can appear at 33%, 66%, and 100% damage. The app pauses battle input while the game counts down and selects a reward, then checks that the overlay has closed before continuing. **Stop** interrupts the wait.

After an overlay, the app can relocate a troop or hero portrait if the troop bar moved. If the 50% farming exit is enabled, final damage can advance during the exit confirmation.

Run the simulated overlay tests with `python -m unittest discover -s tests -p test_event_rewards.py -v`.
