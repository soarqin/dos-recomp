# Keep the storage locations used by earlier browser and iOS releases.
set(DOS_WEB_SAVES "/saves")
set(DOS_PREF_NAME "Angel2")

add_dos_port(Angel2 0 1 21 23 25 27 29 33 35 37 44 46)

if(BUILD_TESTING)
    add_executable(angel2_mouse EXCLUDE_FROM_ALL tests/mouse.c)
    target_link_libraries(angel2_mouse PRIVATE angel2_core)
endif()
