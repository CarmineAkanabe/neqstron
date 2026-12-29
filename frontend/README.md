# Neqstron frontend

Vue and TypeScript desktop interface for Neqstron. During development, run the API from the repository root and Vite from this folder:

```bash
# Terminal 1, repository root
python -m neqstron --api

# Terminal 2, frontend/
npm ci
npm run dev
```

Run `npm test` for frontend unit tests and `npm run build` to create the production bundle at `dist/`. The release workflow packages that bundle with the Windows executable.
