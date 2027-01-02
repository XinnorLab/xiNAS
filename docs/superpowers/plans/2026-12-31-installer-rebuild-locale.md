# Installer rebuild and locale implementation plan

**Goal** — Restore two update selectors and make the DOCA candidate check independent of locale.
**Architecture** — Tag the two site roles and scope the locale override to the apt query.
**Tech stack** — Ansible, Bash and pytest.
**Specs** — [Update](../../Installer/update-spec.md) and [installer](../../Installer/spec.md).

## Constraints and review focus

Preserve existing task tags and the client NIC gate. Check each role alone,
both together, unrelated GRUB tasks, localized output and absent candidates.

## Tasks

- [ ] In `tests/test_preset_playbooks.py`, pin the role selectors and verify
  the failure with pytest. Tag both roles in `playbooks/site.yml` and verify
  with pytest and Ansible's task listing.
- [ ] In `tests/test_doca_ofed_macsec_preflight.py`, exercise both role
  scripts with a locale-sensitive apt stub. Confirm failure, set the C
  locale on both queries and rerun pytest.
