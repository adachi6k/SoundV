.PHONY: check
check:
	mkdir -p build
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -c player.c -o build/player.o
	verilator --cc --exe --build -j 4 -Wno-fatal --top top -DSOUNDV_EXPORTED --Mdir build/obj soundv.v top.sv -CFLAGS "-I$(CURDIR)" $(CURDIR)/minimal.cpp $(CURDIR)/build/player.o
	build/obj/Vtop game.bin
