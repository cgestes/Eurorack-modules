#pragma once
// Replace only with measured, module-specific coefficients from calibrate.py.
namespace performance {
struct Trim {
    float offset = 0, scale = 1;
};
constexpr Trim inputTrim[8]{}, outputTrim[4]{};
} // namespace performance
