set(assets "${GENERATED}/assets")
if(NOT EXISTS "${assets}/dosports.lst")
    message(FATAL_ERROR "Stage resources with build.py ${DOS_GAME} --game <directory> --generate-only --package-assets")
endif()
target_compile_definitions(${DOS_GAME}_core PRIVATE DOS_PACKAGED)
if(ANDROID OR IOS)
    if(NOT DEFINED DOS_PREF_NAME)
        set(DOS_PREF_NAME "${DOS_GAME}")
    endif()
    target_compile_definitions(dos_display PRIVATE DOS_MOBILE DOS_PORT_ID="${DOS_PREF_NAME}")
endif()
if(IOS)
    enable_language(OBJC)
    target_compile_definitions(dos_display PRIVATE DOS_IOS_SCENE)
    target_sources(${target} PRIVATE "${CMAKE_CURRENT_LIST_DIR}/ios/SceneDelegate.m")
    set_target_properties(${target} PROPERTIES
        MACOSX_BUNDLE_INFO_PLIST "${CMAKE_CURRENT_LIST_DIR}/ios/Info.plist.in"
        XCODE_ATTRIBUTE_CLANG_ENABLE_OBJC_ARC YES
        MACOSX_BUNDLE TRUE MACOSX_BUNDLE_GUI_IDENTIFIER "org.dosports.${DOS_GAME}"
        MACOSX_BUNDLE_BUNDLE_VERSION 1 MACOSX_BUNDLE_SHORT_VERSION_STRING "1.0"
        XCODE_ATTRIBUTE_PRODUCT_BUNDLE_IDENTIFIER "org.dosports.${DOS_GAME}"
        XCODE_ATTRIBUTE_TARGETED_DEVICE_FAMILY "1,2")
    # Xcode flattens individual resource files. Keep the complete DOS tree.
    add_custom_command(TARGET ${target} POST_BUILD
        COMMAND "${CMAKE_COMMAND}" -E copy_directory "${assets}"
            "$<TARGET_BUNDLE_DIR:${target}>/assets" VERBATIM)
elseif(EMSCRIPTEN)
    if(NOT DEFINED DOS_WEB_SAVES)
        set(DOS_WEB_SAVES "/saves-${DOS_GAME}")
    endif()
    set(title "${target}")
    if(EXISTS "${GENERATED}/title.txt")
        file(STRINGS "${GENERATED}/title.txt" title ENCODING UTF-8)
        set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${GENERATED}/title.txt")
    endif()
    set(shell "${CMAKE_CURRENT_BINARY_DIR}/shell.html")
    configure_file("${CMAKE_CURRENT_LIST_DIR}/web/shell.html.in" "${shell}" @ONLY)
    set_target_properties(${target} PROPERTIES SUFFIX ".html")
    file(GLOB_RECURSE resources CONFIGURE_DEPENDS "${assets}/*")
    set_property(TARGET ${target} APPEND PROPERTY LINK_DEPENDS "${shell}" ${resources})
    target_link_options(${target} PRIVATE
        "SHELL:--preload-file '${assets}@/game'" "SHELL:--shell-file '${shell}'"
        -sALLOW_MEMORY_GROWTH=1 -sSTACK_SIZE=4194304 -sFS_DEBUG=1 -lidbfs.js
        -sEXPORTED_RUNTIME_METHODS=FS,IDBFS,addRunDependency,removeRunDependency)
endif()
