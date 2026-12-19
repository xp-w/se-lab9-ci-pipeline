#!/usr/bin/env bash
# Run the pure-unit portion of the lab1/lab3/lab4 suites.
# The overmocked "test" in lab4 is an intentional anti-example: it only calls a Mock
# and never exercises OrderService, so it is not counted as test evidence.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"

echo "::group::lab1 price / tax unit tests"
(cd lab1 && python -m pytest -o addopts= -q tests)
echo "::endgroup::"

echo "::group::lab3 classify unit tests"
(cd lab3 && python -m pytest -o addopts= -q tests)
echo "::endgroup::"

echo "::group::lab4 Stub/Mock unit tests (excluding the non-test anti-example)"
(cd lab4 && python -m pytest -o addopts= -q tests -k "not overmocked_example_documented")
echo "::endgroup::"
