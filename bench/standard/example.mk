# Execute the same host and the same 32 KiB image against both integration paths.
.PHONY: standard-example-test standard-package-example-test
standard-example-test: rtl
standard-example-test: EXAMPLE_RTL := -f build/rtl/soundv.f
standard-package-example-test: package
standard-package-example-test: EXAMPLE_RTL := build/release/soundv.sv

standard-example-test standard-package-example-test: standard-image
	mkdir -p build/$@
	$(CC) $(CFLAGS) -DSV_RAM_KIB=32 -c examples/minimal/standard.c -o build/$@/standard.o
	$(CC) $(CFLAGS) -DD2_MULTI -DD2_SCENES -DSOUNDV_STANDARD -c examples/minimal/reference.c -o build/$@/reference.o
	$(CC) $(CFLAGS) -DD2_MULTI -DD2_SCENES -DSOUNDV_STANDARD -c src/d2.c -o build/$@/mixer.o
	verilator --cc --exe --build -j 4 --top watch --Mdir build/$@/obj $(EXAMPLE_RTL) \
		examples/minimal/top.sv examples/minimal/watch.sv \
		-CFLAGS "-DSV_RAM_KIB=32 -I$(CURDIR)/src -I$(CURDIR)/examples/minimal" \
		$(CURDIR)/examples/minimal/test.cpp $(addprefix $(CURDIR)/build/$@/,standard.o reference.o mixer.o)
	build/$@/obj/Vwatch
