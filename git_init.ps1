cd "c:\Users\marod\Desktop\Fake review\Fake-Reviews-Detection\ReviewGuard-AI"

# Initialize git repository
git init

# Commit 1: Project structure and environment setup
git add README.md .gitignore requirements.txt backend/utils/config.py backend/utils/logging_config.py backend/utils/helpers.py
git commit -m "Initial commit: Project structure and environment setup"

# Commit 2: Backend infrastructure and database connection
git add backend/database/ backend/__init__.py
git commit -m "feat: Implement backend infrastructure and database connection"

# Commit 3: Core ML pipeline logic and schemas
git add backend/models/ backend/ml/ backend/training/
git commit -m "feat: Add Pydantic schemas and core ML pipeline logic"

# Commit 4: FastAPI routes and services
git add backend/api/ backend/main.py backend/tests/
git commit -m "feat: Build FastAPI routes and services"

# Commit 5: Frontend scaffold and configuration
git add frontend/package.json frontend/package-lock.json frontend/vite.config.js frontend/index.html frontend/src/main.jsx frontend/src/index.css
git commit -m "feat: Initialize frontend with Vite, Tailwind, and React"

# Commit 6: Frontend UI components and context
git add frontend/src/components/ frontend/src/context/ frontend/src/services/
git commit -m "feat: Implement UI components, auth context, and API client"

# Commit 7: Frontend pages and root App
git add frontend/src/pages/ frontend/src/App.jsx start.bat train.bat
git commit -m "feat: Complete frontend pages, charts, and final integration"

# Add any remaining files
git add .
git commit -m "chore: Final project adjustments and cleanup"

# Set remote and push
git branch -M main
git remote add origin https://github.com/deepit5656/ReviewGuard-AI.git
git push -u origin main
