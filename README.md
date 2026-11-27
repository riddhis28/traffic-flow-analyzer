# Traffic Flow Network Analyzer

Linear Algebra project: model a road network as Ax = b, solve it with a hand-written Gaussian / Gauss-Jordan engine (exact fractions), and explore rank, free variables, null space and circulation in a React dashboard.

## Requirements
Python 3.10+ and Node.js 18+.

## 1. Backend (port 5000)
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate      macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python run.py
```
The SQLite file is created automatically at `backend/database/traffic.db`.

## 2. Frontend (port 5173)
In a second terminal:
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173. Vite proxies `/api` to the Flask server.

## 3. Tests
```bash
cd backend
pytest -v                              # engine tests + API/database tests
python tests/run_without_pytest.py     # engine tests only, no extra packages
```

## 4. Demo path
1. Dashboard -> open **Sample 2** -> Analyze.
2. Walk through Equations, Matrix, Gaussian, Gauss-Jordan, Solution, Null space.
3. Simulator: t = 30 (valid) then t = 150 (equations hold but flow is negative).
4. Save the network, reload it from "Load saved", open **Sample 3** for two cycles.
5. Learn the Mathematics page for the theory.

## Layout
```
backend/app/{mathematics,algorithms,services,models,routes}   backend/tests   backend/database
frontend/src/{pages,components,services,hooks,utils}
documentation/PROJECT_DOCUMENTATION.md
```
Diagrams in the documentation use Mermaid (renders on GitHub, VS Code with a Mermaid extension, or mermaid.live).
