# Welcome to your Lovable project

## Project info

**URL**: https://lovable.dev/projects/1c61d7b7-1820-4041-9efc-cca3318af2a5

## How can I edit this code?

There are several ways of editing your application.

**Use Lovable**

Simply visit the [Lovable Project](https://lovable.dev/projects/1c61d7b7-1820-4041-9efc-cca3318af2a5) and start prompting.

Changes made via Lovable will be committed automatically to this repo.

**Use your preferred IDE**

If you want to work locally using your own IDE, you can clone this repo and push changes. Pushed changes will also be reflected in Lovable.

The only requirement is having Node.js & npm installed - [install with nvm](https://github.com/nvm-sh/nvm#installing-and-updating)

Follow these steps:

```sh
# Step 1: Clone the repository using the project's Git URL.
git clone <YOUR_GIT_URL>

# Step 2: Navigate to the project directory.
cd <YOUR_PROJECT_NAME>

# Step 3: Install the necessary dependencies.
npm i

# Step 4: Start the development server with auto-reloading and an instant preview.
npm run dev
```

**Edit a file directly in GitHub**

- Navigate to the desired file(s).
- Click the "Edit" button (pencil icon) at the top right of the file view.
- Make your changes and commit the changes.

**Use GitHub Codespaces**

- Navigate to the main page of your repository.
- Click on the "Code" button (green button) near the top right.
- Select the "Codespaces" tab.
- Click on "New codespace" to launch a new Codespace environment.
- Edit files directly within the Codespace and commit and push your changes once you're done.

## What technologies are used for this project?

This project is built with:

- Vite
- TypeScript
- React
- shadcn-ui
- Tailwind CSS

## How can I deploy this project?

Simply open [Lovable](https://lovable.dev/projects/1c61d7b7-1820-4041-9efc-cca3318af2a5) and click on Share -> Publish.

## Can I connect a custom domain to my Lovable project?

Yes, you can!

To connect a domain, navigate to Project > Settings > Domains and click Connect Domain.

Read more here: [Setting up a custom domain](https://docs.lovable.dev/tips-tricks/custom-domain#step-by-step-guide)

## Run the full application on Windows

Install the Python dependencies from the project root:

```powershell
python -m pip install -r requirements.txt
```

Start the backend from an elevated PowerShell so Npcap can capture packets:

```powershell
cd dataset
python -m uvicorn websocket_server:app --host 127.0.0.1 --port 8000
```

In another PowerShell, start the frontend:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:8080`, go to the Real-Time Dashboard, select an authorized network interface, and choose **Start Live Capture**. The dashboard uses the saved test dataset until live capture is explicitly started.
