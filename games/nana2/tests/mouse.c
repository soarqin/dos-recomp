#include "tests/live.h"

int main(void) {
    live_start();
    // Advance the opening and dialogue through the ordinary campaign route.
    live_move(10445, 320, 200);
    live_click(10500, 320, 200, SDL_BUTTON_LEFT);
    live_click(20500, 320, 200, SDL_BUTTON_LEFT);
    live_click(22500, 320, 200, SDL_BUTTON_LEFT);
    for (int ms = 23600; ms <= 88000; ms += 165)
        live_click(ms, 320, 200, SDL_BUTTON_LEFT);
    live_click(90000, 320, 200, SDL_BUTTON_RIGHT);
    // Three real movements select Save. Keep the physical pointer still
    // through the first-slot selection and confirmation.
    for (int i = 0; i < 3; ++i)
        live_move(90445 + 100 * i, 320, 225 + 25 * i);
    for (int ms = 91000; ms <= 93000; ms += 1000)
        live_click(ms, 320, 275, SDL_BUTTON_LEFT);
    live_until(93500);
    live_stop();
    return 0;
}
