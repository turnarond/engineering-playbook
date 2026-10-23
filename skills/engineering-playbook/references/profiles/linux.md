# Linux Profile

- Host build/test is the fast inner loop; use CMake/Make and the project's test command.
- Do not claim device behavior from host tests; mark device-only items as pending or run the device profile.
- Local service smoke: start on a loopback/ephemeral port, verify the endpoint/auth, then stop cleanly.
- Keep secrets out of scripts; read credentials from environment variables or the user's secure input.
