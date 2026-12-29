add_dos32_port(KkndPort)
target_sources(kknd_images PRIVATE src/carry.c)
target_include_directories(kknd_images PRIVATE "${PCRECOMP}/runtime/recomp16")
