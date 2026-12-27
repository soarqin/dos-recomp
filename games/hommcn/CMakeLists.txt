add_dos32_port(HommCN)
target_sources(hommcn_images PRIVATE src/carry.c)
target_include_directories(hommcn_images PRIVATE "${PCRECOMP}/runtime/recomp16")
target_sources(hommcn_core PRIVATE src/disc.c)
