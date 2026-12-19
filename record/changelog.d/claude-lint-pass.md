### Changed

- A whole `luria lint` is one read pass, so each scheme is loaded once per lint instead of once per check, report and status section ([ADR-163](record/decisions.d/ADR-163.md)). The pass moved from the views into `luria/read_pass.py`, and `load_scheme` answers from it for every caller inside one; a write the process makes inside a pass is still seen. On nucleation a warm lint takes 116 s instead of 133 s, with byte-identical output.
