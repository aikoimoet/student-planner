# Deploy to Render.com (Always Online)

## Step 1: Push to GitHub
```bash
git init
git add .
git commit -m "Initial commit"
```
Create a new GitHub repo and push:
```bash
git remote add origin https://github.com/YOUR_USERNAME/student-planner.git
git branch -M main
git push -u origin main
```

## Step 2: Deploy on Render
1. Go to https://render.com and sign up (free)
2. Click "New" → "Blueprint"
3. Connect your GitHub repo
4. Render will read `render.yaml` and auto-configure everything
5. Click "Apply" and wait 2-3 minutes
6. Your app will be live at `https://student-planner-xxx.onrender.com`

## What's Free on Render
- Web service: Always running
- PostgreSQL database: 1GB storage
- Custom domain support
- HTTPS automatically

## After Deploy
- The app stays online 24/7
- Accessible from any device, any network
- No need to keep your computer running
- Auto-deploys when you push to GitHub

