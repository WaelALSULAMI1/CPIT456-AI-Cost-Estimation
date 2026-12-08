# Frontend Implementation Documentation

## 1. Overview

The Estima frontend is the web interface for the CPIT456 AI Cost Estimation project.

It provides a workspace for software project estimation, model comparison, reference documentation, and estimation history.

The frontend is developed using HTML, CSS, and JavaScript.

**Current status:** Frontend UI implemented locally. Live backend integration is pending.

## 2. Frontend Structure

The frontend directory contains:

```text
frontend/
├── index.html
├── styles.css
├── app.js
└── README.md
```

- `index.html`: Main application structure and interface.
- `styles.css`: Application styling, layouts, and visual components.
- `app.js`: Navigation, interface interactions, form handling, and API communication.
- `README.md`: Frontend-specific documentation.

## 3. Implemented Interface Pages

### 3.1 Overview Dashboard

Provides an overview of the estimation system, including:
- Project estimation summary.
- Estimated software size.
- COCOMO I and COCOMO II reference results.
- Navigation to estimation and comparison features.

### 3.2 New Estimation

Provides a form for entering project estimation inputs:
- Estimation method.
- Calculation engine (Formula or AI).
- Project size (KLOC).
- Development mode.
- Cost per person-month.
- Hours per person-month.

The interface is designed to send structured requests to the backend API.

### 3.3 Compare Models

Allows users to compare multiple estimation methods using shared project inputs.

It supports selecting formula-based and AI-based estimation methods.

### 3.4 Library Case Study

Displays the documented University Library Management System case study.

It includes:
- Function points.
- Estimated code size.
- Effort comparison charts.
- Detailed estimation results table.
- CSV export.

The displayed case study values are hypothetical planning assumptions, not observed project outcomes.

### 3.5 Estimation History

Provides a local history view for recent estimation requests.

History is saved in the current browser only. No database is used.

### 3.6 Method Guide

Provides information about supported estimation methods, their required inputs, and calculation engines.

### 3.7 API Settings

Allows users to configure the backend API base URL and test the connection.

Default API URL:

`http://127.0.0.1:8000`

## 4. Backend Integration

The frontend is designed to communicate with the FastAPI backend.

Expected API endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Check service availability |
| GET | `/metadata` | Retrieve supported methods and inputs |
| POST | `/estimate` | Perform one estimation |
| POST | `/estimate/compare` | Compare multiple estimations |

The backend must call the existing estimation engine:

`models/course_estimation.py`

The frontend must not duplicate estimation equations.

## 5. Current Integration Status

The frontend interface has been implemented locally.

However, live estimation requests are not yet available because the FastAPI backend still needs to be implemented and connected.

During the current connection test, the API returned HTTP 404.

This integration will be completed in the backend development phase.

## 6. Development and Testing

The frontend can be served locally using Python's HTTP server.

From the repository root:

```bash
py -m http.server 5501 --directory frontend
```

Open:

`http://127.0.0.1:5501`

Use an available port if 5501 is unavailable.

When the FastAPI backend is running on port 8000, keep the frontend development server on a different port.

## 7. Next Development Steps

1. Implement the FastAPI backend.
2. Connect the frontend to the estimation engine.
3. Implement and test the estimation endpoints.
4. Connect the model comparison interface.
5. Verify results against the documented case study.
6. Perform end-to-end application testing.

---

**Project:** CPIT456 AI Cost Estimation

**Frontend status:** UI implemented locally; backend integration pending.