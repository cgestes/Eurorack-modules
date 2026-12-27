FQBN := teensy:avr:teensy41:usb=serialmidiaudio,opt=o3std,speed=600
CLI ?= arduino-cli
CPP := -std=c++17 -Wall -Wextra -Werror -ffp-contract=fast
SOURCES := probe.cpp Bambam/engine.cpp
SKETCH := Bambam/Bambam.ino Bambam/engine.cpp
HEADERS := Bambam/mods.h Bambam/engine.h Bambam/player.h Bambam/generated.h
PANEL_HEADERS := Bambam/panel.h Bambam/screen.h Bambam/scope.h

.PHONY: all firmware check bench sanitize
all: check firmware
Bambam/mods.h: Bambam/generated.h
	@test -f $@ || node bank.mjs
Bambam/generated.h: bank.mjs ../plus.html
	node bank.mjs

build:
	mkdir -p build

firmware: $(SKETCH) $(HEADERS) | build
	$(CLI) compile --fqbn $(FQBN) --build-path "$(CURDIR)/build/arm" --build-property 'recipe.hooks.postbuild.1.pattern=' Bambam
	cp build/arm/Bambam.ino.hex build/BAMBAM-41-USB.hex
	zip -q - $(SKETCH) $(HEADERS) > build/BAMBAM-41-sketch.zip

build/probe: $(SOURCES) $(HEADERS) | build
	$(CXX) $(CPP) -O3 $(SOURCES) -o $@

build/probe48: $(SOURCES) $(HEADERS) | build
	$(CXX) $(CPP) -O3 -DBB_RATE=48000 $(SOURCES) -o $@

bench: build/probe
	./build/probe 100

sanitize: $(SOURCES) $(HEADERS) $(PANEL_HEADERS) $(SKETCH) test/Arduino.h test/panel.cpp | build
	$(CXX) $(CPP) -O1 -g -fsanitize=address,undefined,float-cast-overflow -fno-sanitize-recover=all $(SOURCES) -o build/sanitize
	./build/sanitize >/dev/null
	$(CXX) $(CPP) -O1 -g -fsanitize=address,undefined,float-cast-overflow -fno-sanitize-recover=all -Itest test/panel.cpp Bambam/engine.cpp -o build/sanitize-panel
	./build/sanitize-panel >/dev/null

build/controls: test/controls.cpp test/Arduino.h $(SKETCH) $(HEADERS) | build
	$(CXX) $(CPP) -O2 -Itest test/controls.cpp Bambam/engine.cpp -o $@

check: build/probe build/probe48 build/controls build/screen.raw
	./build/controls
	node check.mjs

# Use the drivers already installed by the connected modul.arcore project.
PANEL_LIBS ?= $(HOME)/src/eurozic/modul.arcore/teensy-modular-core/.pio/libdeps/teensy41
.PHONY: panel preview
panel: $(SKETCH) $(HEADERS) $(PANEL_HEADERS) | build
	mkdir -p build/panel-src/Bambam
	cp Bambam/engine.cpp $(HEADERS) $(PANEL_HEADERS) build/panel-src/Bambam/
	(echo '#define BB_PANEL 1'; cat Bambam/Bambam.ino) > build/panel-src/Bambam/Bambam.ino
	$(CLI) compile --fqbn $(FQBN) --build-path "$(CURDIR)/build/panel-arm" --build-property 'recipe.hooks.postbuild.1.pattern=' --library "$(PANEL_LIBS)/ILI9341_T4" --library "$(PANEL_LIBS)/Trill" build/panel-src/Bambam
	cp build/panel-arm/Bambam.ino.hex build/BAMBAM-41-Panel.hex
	cd build/panel-src && zip -q - Bambam/* > ../BAMBAM-41-Panel-sketch.zip

build/panel-test: test/panel.cpp test/Arduino.h $(SKETCH) $(HEADERS) $(PANEL_HEADERS) | build
	$(CXX) $(CPP) -O2 -Itest test/panel.cpp Bambam/engine.cpp -o $@

build/screen.raw: build/panel-test
	./build/panel-test > $@.tmp && mv $@.tmp $@

preview: build/screen.raw
	ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb565le -s 320x240 -i $< -frames:v 1 build/BAMBAM-panel.png

.PHONY: monitor monitor-stop
build/bambam-monitor: monitor.c | build
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror $< $$(pkg-config --cflags --libs portaudio-2.0) -o $@

monitor:
	@if lsof -t -a -c bambam-monitor "$(CURDIR)/build/bambam-monitor" >/dev/null 2>&1; then echo "Monitor already running"; else $(MAKE) build/bambam-monitor && ./build/bambam-monitor; fi

monitor-stop:
	@pids=$$(lsof -t -a -c bambam-monitor "$(CURDIR)/build/bambam-monitor" 2>/dev/null) || exit 0; kill -INT $$pids

.PHONY: motion-test
check: motion-test
motion-test: $(HEADERS) test/motion.cpp Bambam/engine.cpp | build
	$(CXX) $(CPP) -O1 -g -fsanitize=address,undefined,float-cast-overflow -fno-sanitize-recover=all test/motion.cpp Bambam/engine.cpp -o build/motion
	./build/motion
