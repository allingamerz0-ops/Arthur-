#include "aether/core.hpp"

#include <iostream>

int main() {
    aether::CoreEngine engine;
    for (int i = 0; i < 60; ++i) {
        engine.predict(1.0 / 60.0);
        aether::RadarSample radar{static_cast<double>(i) / 60.0, 37.8, 0.82};
        engine.fuseRadar(radar);
    }

    const auto state = engine.state();
    std::cout << "AetherTrack Core Demo\n";
    std::cout << "speed_kmh=" << aether::speedKmh(state.velocity) << "\n";
    std::cout << "position=(" << state.position.x << "," << state.position.y << "," << state.position.z << ")\n";
    return 0;
}

