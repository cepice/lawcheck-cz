# Přispívání / Contributing

## Česky

1. **Nahlášení falešného poplachu**: otevřete issue s ID nálezu (např. z `out/summary.json`), citací zákona a krátkým vysvětlením, proč je nález chybný.
2. **Nová kontrola**: přidejte ji do `scripts/` jako samostatný skript nebo do `formal/rules.py` jako funkci s dekorátorem `@rule`, přiložte test s malou syntetickou ukázkou dat.
3. Data e-Sbírky nestahujte do repa – velké dumpy jsou v `.gitignore`; skripty by si je měly stahovat z https://opendata.eselpoint.cz/datove-sady-esbirka/.
4. Skripty spouštějte jako `python -X utf8 ...` (Windows: výchozí stdout je cp1250).

## English

1. **Report a false positive**: open an issue with the finding id (e.g. from `out/summary.json`), the act citation and a short explanation of why it is wrong.
2. **Add a check**: put it in `scripts/` as a standalone script or in `formal/rules.py` as a function with the `@rule` decorator, and include a test with a small synthetic data fixture.
3. Do not commit e-Sbírka data – the large dumps are in `.gitignore`; scripts should download them from https://opendata.eselpoint.cz/datove-sady-esbirka/.
4. Run scripts as `python -X utf8 ...` (on Windows stdout defaults to cp1250).
