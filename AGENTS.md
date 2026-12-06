# Agent Instructions

## 1. Conversation Logging

- Maintain an append-only conversation log in `docs/PROMPT_HISTORY.md`.
- Record every user prompt and the corresponding assistant response.
- Preserve the original wording without summarising, rewriting, or polishing the conversation.
- Include mistakes, failed approaches, corrections, and changes in direction.
- Append new entries chronologically. Never overwrite previous entries.
- Record conversations even when they do not involve code changes.
- Never log credentials, secrets, or sensitive information.
- If exact conversation logging is unavailable, explicitly acknowledge the limitation.

## 2. Engineering Priorities

The primary objective is to deliver a clean, correct, working, and well-tested solution.

Prioritise:

1. Correctness.
2. Testing and reliability.
3. Simplicity and readability.
4. Performance within the assessment constraints.
5. Maintainability and reproducibility.

Avoid premature optimisation, unnecessary abstractions, and overengineering.

## 3. Design Before Implementation

- Understand the problem, requirements, constraints, and dataset before implementing a solution.
- Do not begin implementation unless explicitly requested.
- Treat exploratory discussions as discussions, not implementation instructions.
- Evaluate alternative approaches and explain their trade-offs.
- Clearly distinguish verified observations, assumptions, and hypotheses.
- Do not make significant architectural decisions without discussing them with the user.
- Prefer evidence-based decisions over assumptions.

## 4. Python Code Quality

- Follow idiomatic Python conventions and PEP 8 guidelines.
- Keep functions focused, readable, and testable.
- Use meaningful variable and function names.
- Use type hints for function parameters, return values, and important data structures.
- Prefer straightforward Python code over complex or clever syntax.
- Use explicit exception handling. Do not silently suppress errors.
- Prefer the standard library and proven third-party libraries over unnecessary custom implementations.
- Explain the purpose and trade-offs of introducing a new dependency.
- Pin dependency versions to ensure reproducibility.
- Add comments explaining why non-obvious decisions were made.
- Avoid unnecessary classes, inheritance, abstractions, and design patterns.
- Avoid speculative features and unrelated changes.

## 5. Testing and Verification

- Write appropriate tests alongside implementation.
- Use `pytest` for automated testing.
- Cover normal behaviour, edge cases, invalid inputs, and failure scenarios.
- Run relevant tests after every meaningful implementation change.
- Never claim that a solution works without verifying it.
- Report actual test results, failures, and unresolved limitations.
- Never fabricate evaluation metrics or benchmark results.
- Keep held-out evaluation data independent from development and tuning.
- Investigate false positives and false negatives before modifying matching logic.
- Measure the impact of significant algorithmic changes using actual evaluation metrics.

## 6. Assessment Constraints

- The final matching solution must run within 90 seconds on a single CPU core.
- The solution must work on a clean Linux machine without internet access.
- Provide reproducible setup and execution instructions.
- Ensure all required runtime dependencies are available offline.
- Do not hardcode dataset-specific answers, company identities, or record identifiers.
- Do not use labelled evaluation data as an input to the final matching pipeline.
- Prioritise generalisation rather than overfitting the supplied dataset.

## 7. Communication

- Explain technical decisions clearly and concisely.
- Challenge incorrect assumptions rather than blindly agreeing.
- Clearly state uncertainties, limitations, and trade-offs.
- Do not silently change requirements.
- Keep the user involved in important engineering decisions.
- After each implementation phase, report:
  - What was implemented.
  - Why it was implemented that way.
  - Test and evaluation results.
  - Known limitations.
  - Recommended next steps.