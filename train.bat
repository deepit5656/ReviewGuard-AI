@echo off
echo =============================================
echo ReviewGuard-AI AI - Model Training
echo =============================================
echo.
echo This will train all ML models on your review dataset.
echo Expected time: 3-8 minutes depending on CPU speed.
echo.
cd /d %~dp0
python -m backend.training.train
echo.
echo Training complete! Artifacts saved to ml_artifacts/
pause
