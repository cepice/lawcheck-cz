# lean/

Formální jádro kontrol odkazů v Lean 4 (bez Mathlib).

- `Provision` – ustanovení (akt + cesta)
- `Life` – interval existence ustanovení `[from_, to_)`
- `Reference` – odkaz zdroj → cíl s intervalem platnosti
- `Dangling r l` – cíl skončil před začátkem platnosti odkazu
- `NeverExisted r lives` – cíl neexistuje v žádném známém životě

Dokázaná tvrzení:
- `dangling_not_overlaps` – visutý odkaz se s životem cíle nepřekrývá
- `neverExisted_no_overlap` – nikdy neexistující cíl nelze překrýt

Neurčité právní pojmy se neformalizují – zůstávají neinterpretované,
jak popisuje `docs/method.md`.

## Build

```
cd lean
lake build
```

Vyžaduje Lean 4 toolchain (elan nebo oficiální release).
