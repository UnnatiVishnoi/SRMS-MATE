# Installation Guide — SRMS-MATE

This guide explains how to install SRMS-MATE on a computer, without any special technical knowledge.

## 1. Prerequisites: install Docker Desktop

SRMS-MATE runs thanks to a piece of software called **Docker Desktop**, which lets the application run without a complex installation.

1. Download Docker Desktop from the official website: https://www.docker.com/products/docker-desktop
2. Install the software by following the on-screen instructions (your computer may need to restart).
3. Launch Docker Desktop and wait until the whale icon in the bottom-right corner of the screen is stable (no longer blinking). This means Docker is ready.

You only need to perform this step once.

## 2. Install SRMS-MATE

1. Unzip the `GIMAO_installation.zip` folder you received, anywhere you like on your computer (for example, on the Desktop).
2. Open the extracted folder.
3. Check that Docker Desktop is running (stable whale icon).
4. Double-click **`install.bat`**.
5. A black window opens and shows the installation progress (download, startup, database initialization). This may take several minutes depending on your internet connection, especially the first time.
6. When finished, the application opens automatically in your browser at **http://localhost**.

If a window displays an error mentioning Docker, Docker Desktop is not running: open it, wait until the whale icon is stable, then run `install.bat` again.

## 3. Sign in

A single account is created automatically during installation, with the **SRMS-MATE Manager** role (full access):

- Address: http://localhost
- Username: `responsable`
- No password is set initially: on your first sign-in, the application prompts you to create one.

No other data (equipment, users, interventions, etc.) is preloaded: the database starts empty, ready to receive your organization's real data.

### Load a demo dataset (optional)

For training or classroom use, a sample dataset (equipment, users, interventions, stock) can be loaded from within the application itself: once signed in with the SRMS-MATE Manager account, the **Load Demo Data** button is available on the dashboard.

Warning: this action **deletes all existing data** before loading the demo dataset. A confirmation is requested before it runs. Never use it on a database containing real data.

## 4. Day-to-day use

Once installed, the application remains available as long as Docker Desktop is running. Simply open a browser and go to **http://localhost**; no script needs to be run again.

## 5. Update the application

When a new version is available:

1. Check that Docker Desktop is running.
2. Double-click **`update.bat`** in the same folder.
3. Wait for the "Update complete" message; the application then reopens automatically in your browser.

Data already saved (equipment, interventions, users, etc.) is preserved during an update and is never deleted by this process.

## Troubleshooting

Contact the person who gave you this guide and include:
- the error message shown on screen (a screenshot, if possible);
- the step of the guide where the problem occurred.
