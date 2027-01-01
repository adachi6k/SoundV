# Only deterministic public signals enter the CI report.
D2_AUDIT_PROFILE ?= scene
.PHONY: d2-audit
d2-audit: $(D2)/render $(D2)/render-$(D2_AUDIT_PROFILE) $(D2)/$(D2_AUDIT_PROFILE).elf d2-probe
	$(CROSS)objcopy -O binary $(D2)/$(D2_AUDIT_PROFILE).elf $(D2)/audit-code.bin
	CROSS="$(CROSS)" python3 -B tests/d2_audit.py $(D2_AUDIT_PROFILE)
