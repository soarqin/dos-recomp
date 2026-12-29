file(READ "${GENERATED}/modules.txt" ed1_modules)
string(REPLACE " " ";" ed1_modules "${ed1_modules}")
add_dos_port(Ed1Native ${ed1_modules})
add_cd_audio(ed1_core)
