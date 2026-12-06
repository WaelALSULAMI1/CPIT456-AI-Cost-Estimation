# AGENTS.md

## 1. Project Overview

This is a CPIT 456 academic project for software cost and effort estimation using Machine Learning, COCOMO I, and COCOMO II.

Prioritize simplicity, maintainability, accuracy, and system integration.

## 2. Code Quality

- Follow Clean Code principles.
- Apply SOLID principles where appropriate without overengineering.
- Avoid code smells, duplicated logic, dead code, and unused imports.
- Avoid excessively long methods, classes, and parameter lists.
- Use meaningful and consistent naming conventions.
- Keep the code readable and easy for students to understand and explain.
- Avoid unnecessary abstractions and design patterns.

## 3. Comments and Documentation

- Do not add excessive or redundant comments.
- Do not write comments explaining obvious code.
- Use comments only when necessary to explain complex logic, formulas, or important technical decisions.
- Remove outdated comments when modifying existing code.

## 4. File and Dependency Management

- Inspect the existing project structure before creating new files.
- Do not create unnecessary files, folders, classes, or helper functions.
- Prefer extending existing implementations over creating new ones.
- Do not introduce unnecessary libraries or dependencies.
- Remove unused dependencies when they are no longer needed.
- Avoid temporary and redundant files.

## 5. Code Reuse and Integration

- Search the existing codebase before implementing any functionality.
- Reuse existing functions, classes, utilities, and API endpoints whenever possible.
- Maintain a single source of truth for shared calculations and business logic.
- Do not implement the same calculation separately in the frontend, backend, and AI components.
- Keep the frontend, backend, and AI model compatible.
- Shared files may be created or modified when necessary for system integration.
- Modifications to other components are allowed when required, provided existing functionality is preserved.
- Communicate significant changes to shared functions, API contracts, and data structures.

## 6. Mathematical Accuracy

- Use documented COCOMO I and COCOMO II formulas.
- Maintain consistent units across all components.
- Document important coefficients and mathematical assumptions.
- Avoid hardcoded calculation results.
- Ensure displayed results match the actual backend and model outputs.

## 7. Development Workflow

- Understand the existing implementation before making changes.
- Keep changes focused on the requested task.
- Do not rewrite working components without a valid technical reason.
- Remove obsolete code when replacing an implementation.
- Do not introduce unrelated features or unnecessary complexity.
- Ask for clarification before making major architectural changes.
- Verify that changes work with the existing system before completing the task.

## 8. Project Scope

- AI: Python and Machine Learning.
- Backend: Python and FastAPI.
- Frontend: HTML, CSS, and JavaScript.
- Do not introduce additional frameworks, authentication, databases, or infrastructure unless explicitly requested.

The goal is a simple, accurate, integrated, and maintainable academic project.
