# DebtToDream Planner - debt payoff and wedding/event savings planner
# Developer: Syed Abue Tayeb Al-Zeyed
"""python -m debttodream  -> runs the development server on 127.0.0.1:8000"""
import uvicorn

if __name__ == "__main__":
    uvicorn.run("debttodream.web.app:app", host="127.0.0.1", port=8000)
