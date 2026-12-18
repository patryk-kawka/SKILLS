# Harness bezpieczeństwa i higieny (`hooks.json`)

Lekki, deterministyczny zestaw 3 hooków Antigravity (0 tokenów kontekstu, wyłącznie stdlib Pythona):

| Hook | Zdarzenie | Akcja |
|---|---|---|
| `protect-files-and-secrets` | `PreToolUse` (`read_file\|write_file\|edit_file`) | **DENY** na `.env`/klucze/poświadczenia (poza `.env.example`/`.sample`/`.template`) oraz **DENY** na zapis/edycję w `data/raw/` (odczyt `data/raw/` pozostaje dozwolony). |
| `guard-shell-and-git` | `PreToolUse` (`run_command`) | **DENY** na podgląd `.env`/sekretów w shellu, zapis/usuwanie w `data/raw/`, `git commit` (w tym `commit -a`) z danymi (`.csv`, `.parquet`, `.xlsx`, `.pkl`, `.joblib`, `.sqlite`), sekretami lub plikami > 5 MB oraz destrukcyjny SQL (`DROP DATABASE/SCHEMA`, `TRUNCATE`, `DELETE`/`UPDATE` bez `WHERE` — także z pliku `.sql` przez `-f`/`--file`/`-i`/`<`). **FORCE_ASK** na notatniki `.ipynb` z niewyczyszczonymi `outputs` w `git commit`, destrukcyjny git/shell (`push --force`, `push ... main/master`, `reset --hard`, `clean -f`, `checkout -- .`, rekurencyjne usuwanie poza cache'ami) oraz `DROP TABLE/VIEW`, `ALTER TABLE ... DROP` i `DELETE`/`UPDATE` z `WHERE`. |
| `python-syntax-check` | `PostToolUse` (`write_file\|edit_file`) | Cichy (`{}`) dla poprawnego `.py`; przy `SyntaxError` natychmiast zwraca lokalizację błędu składni (`ast.parse`, bez `.pyc`). |

## Tymczasowe wyłączenie pojedynczego hooka
Zmień `"enabled": true` na `"enabled": false` przy wybranym hooku w `hooks.json`.

## Instalacja na innym komputerze (np. w pracy)
- **W konkretnym projekcie:** skopiuj `hooks.json` oraz folder `hook-scripts/` do `.agents/` w katalogu głównym projektu.
- **Globalnie (Windows PowerShell — jedno źródło prawdy):**
  ```powershell
  New-Item -ItemType HardLink -Path "$env:USERPROFILE\.gemini\config\hooks.json" -Target "<sciezka>\SKILLS\hooks\hooks.json"
  New-Item -ItemType Junction -Path "$env:USERPROFILE\.gemini\config\hook-scripts" -Target "<sciezka>\SKILLS\hooks\hook-scripts"
  ```
