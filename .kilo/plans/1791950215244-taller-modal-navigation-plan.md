# Plan: Taller Modal Navigation & Personal Page Filter

## Goal
1. Add "Paso anterior" (previous step) button to taller modal in habilidades page
2. Implement backend API to decrement `ultimopaso` in `UsuarioTaller`
3. Filter personal page to show only talleres with `ultimopaso > 0`

---

## Affected Files

| File | Changes |
|------|---------|
| `backend/services.py` | Add `retroceder_paso` method to `UsuarioTallerService` |
| `main.py` | Add `POST /api/talleres/{id}/retroceder` endpoint; filter personal page query |
| `frontend/templates/habilidades.html` | Add "Paso anterior" button, JS handler, conditional display |
| `frontend/static/css/styles.css` | Style for new button; **convert modal from bottom sheet to centered pop-up** |

---

## Implementation Tasks

### 1. Backend: Add `retroceder_paso` Service Method
**File:** `backend/services.py` (class `UsuarioTallerService`)

```python
def retroceder_paso(self, db: Session, user_id: int, taller_id: int) -> Optional[UsuarioTaller]:
    progreso = self.get_progreso(db, user_id, taller_id)
    if not progreso or progreso.ultimopaso <= 1:
        return None  # Already at first step or no progress
    progreso.ultimopaso -= 1
    progreso.terminado = False  # Unmark completion if going back
    db.commit()
    db.refresh(progreso)
    return progreso
```

### 2. Backend: Add API Endpoint
**File:** `main.py` (after line 441, before `# Admin Routes`)

```python
@app.post("/api/talleres/{taller_id}/retroceder")
async def retroceder_paso(
    taller_id: int,
    user: User = Depends(require_user),
    db: Session = Depends(get_db)
):
    taller = taller_service.get(db, taller_id)
    if not taller:
        raise HTTPException(status_code=404, detail="Taller no encontrado")
    progreso = usuario_taller_service.retroceder_paso(db, user.id, taller_id)
    if not progreso:
        return {"ok": False, "message": "Ya estás en el primer paso"}
    total_pasos = len(paso_taller_service.get_by_taller(db, taller_id))
    paso_actual = paso_taller_service.get_paso(db, taller_id, progreso.ultimopaso)
    return {
        "ok": True,
        "terminado": False,
        "ultimopaso": progreso.ultimopaso,
        "total": total_pasos,
        "descripcion_paso": paso_actual.descripcion if paso_actual else "",
    }
```

### 3. Backend: Filter Personal Page Query
**File:** `main.py` (line 225)

Change:
```python
ut_list = usuario_taller_service.get_iniciados_by_usuario(db, user.id)
```

To:
```python
ut_list = db.query(UsuarioTaller).filter(
    UsuarioTaller.userid == user.id,
    UsuarioTaller.ultimopaso > 0
).all()
```

### 4. Frontend: Update Modal HTML
**File:** `frontend/templates/habilidades.html` (around line 126-130)

Replace single button with button group:
```html
<div class="taller-modal-actions">
    <button id="btnRetroceder" class="btn btn-secondary" onclick="retrocederPaso()" style="display:none">
        ‹ Paso anterior
    </button>
    <button id="btnAvanzar" class="btn btn-primary" onclick="avanzarPaso()">
        Siguiente paso ›
    </button>
</div>
```

### 5. Frontend: Update JavaScript
**File:** `frontend/templates/habilidades.html` (script section)

- Add `retrocederPaso()` function (mirrors `avanzarPaso()` but calls `/retroceder`)
- In `renderModal()`: show/hide "Paso anterior" based on `currentUltimoPaso > 1`
- Update `btnAvanzar` text logic for last step

```javascript
async function retrocederPaso() {
    if (!IS_LOGGED_IN) { showToast('Inicia sesión para guardar tu progreso.'); return; }
    try {
        const res = await fetch(`/api/talleres/${currentTallerId}/retroceder`, { method: 'POST' });
        const data = await res.json();
        if (!data.ok) { showToast(data.message); return; }
        // Re-fetch to get updated paso description
        const r2 = await fetch(`/api/talleres/${currentTallerId}/pasos`);
        renderModal(await r2.json());
    } catch(e) { showToast('Error al retroceder el paso.'); }
}

function renderModal(data) {
    // ... existing code ...
    if (!currentTerminado && pasoObj) {
        currentUltimoPaso = paso;
        // Show/hide retroceder button
        document.getElementById('btnRetroceder').style.display = currentUltimoPaso > 1 ? 'inline-flex' : 'none';
        // Update avanzar button text
        document.getElementById('btnAvanzar').textContent = paso < currentTotal ? 'Siguiente paso ›' : 'Terminar taller ✓';
    }
}
```

### 6. Frontend: Convert Modal to Centered Pop-up
**File:** `frontend/static/css/styles.css` (lines 1198-1224)

Change the taller modal from bottom sheet to centered pop-up:
```css
.taller-modal-backdrop {
    position: fixed;
    inset: 0;
    background: rgba(0,0,0,.55);
    z-index: 1200;
    display: flex;
    align-items: center;        /* changed from flex-end */
    justify-content: center;
    padding: 20px;
}

.taller-modal {
    background: var(--surface);
    border-radius: 16px;        /* changed from 20px 20px 0 0 */
    width: 100%;
    max-width: 500px;           /* slightly wider for centered look */
    max-height: 85vh;
    overflow-y: auto;
    padding: 24px;
    position: relative;
    box-shadow: 0 24px 60px rgba(0,0,0,.28);
    animation: modalPopIn 0.28s cubic-bezier(0.16, 1, 0.3, 1);
}

@keyframes modalPopIn {
    0% {
        opacity: 0;
        transform: scale(0.94);
    }
    100% {
        opacity: 1;
        transform: scale(1);
    }
}

.taller-modal-close {
    position: absolute;
    top: 12px;
    right: 12px;
    background: var(--line);
    border: none;
    color: var(--muted);
    width: 32px;
    height: 32px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    transition: all 0.2s ease;
}
.taller-modal-close:hover {
    background: var(--muted);
    color: white;
}
```

Also update `.taller-modal-actions` to use flex row with gap:
```css
.taller-modal-actions {
    margin-top: 20px;
    display: flex;
    gap: 10px;
    justify-content: center;
}
.taller-modal-actions .btn {
    flex: 1;
    max-width: 160px;
    padding: 12px;
    font-size: 0.9rem;
    border-radius: 10px;
}
```

---

## Validation Plan

1. **Start a taller** → click "Siguiente paso" → verify `ultimopaso` increments in DB
2. **Go back** → click "Paso anterior" → verify `ultimopaso` decrements (min 1)
3. **Complete taller** → advance to last step → click "Terminar taller" → verify `terminado=true`
4. **Go back from completed** → click "Paso anterior" → verify `terminado=false`, `ultimopaso` decrements
5. **Personal page** → verify only talleres with `ultimopaso > 0` appear
6. **Edge case**: Try "Paso anterior" on step 1 → should show toast "Ya estás en el primer paso"

---

## Risks / Edge Cases

| Risk | Mitigation |
|------|------------|
| User goes back from completed state | Set `terminado=false` when decrementing |
| Race conditions | DB commits are atomic; single user per session |
| Non-logged-in users | Both endpoints require `require_user` dependency |
| `ultimopaso` null in DB | Column has `default=1`, not nullable; filter is defensive |

---

## Open Questions (Resolved)

1. **API Design** → New `/retroceder` endpoint (Option A)
2. **Filter Logic** → Add explicit `ultimopaso > 0` filter
3. **Button UX** → Conditional display when `ultimopaso > 1`

---

Ready for implementation.