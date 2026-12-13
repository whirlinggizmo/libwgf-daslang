# wgf_daslang_app(<name> SCRIPTS <dir> [ASSETS <dir>]): a daslang app on libwgf. Its scripts
# are <dir>, with <dir>/main.das the main script (the entry points the host calls: configure, init,
# tick, frame, shutdown, before_reload; frame required). ASSETS: the app's files, copied beside
# its executables at each build (assets/ in the build folder natively, and in web/ and
# web-release/ for the web), so wgf_asset_set_host("assets") finds them everywhere. Beside them
# too, at each build, libwgf's THIRD_PARTY_NOTICES.md as libwgf-THIRD_PARTY_NOTICES.md, which an
# application ships. An app's CMakeLists.txt includes this file and calls it once. Natively it builds:
#   <name>          the dev host: compiles the scripts at start, hot-reloads them as they
#                   change, the AOT C++ of each compiled in (WGF_DASLANG_AOT)
#   <name>_release  the scripts as a standalone daslang context: without a compiler, .das
#                   files beside it, or hot reload (WGF_DASLANG_STANDALONE)
# and for the web (emcmake), into the build's web/ and web-release/ folders:
#   <name>          the dev page: the compiler in the wasm, its scripts fetched from
#                   tools/serve_daslang.py at start, and pushed changes reloaded (WGF_DASLANG_WEB_HOT)
#   <name>_release  the standalone context, linked with daslang's runtime alone, as built for
#                   size in bitcode, and link-time optimized with libwgf
# <name>_aotgen is the host without any generated C++ in it, which writes that C++ at build
# time; for the web it is built for node, since the C++ must come from a daslang with
# wasm32's layouts.
#
# Settings:
#   DASLANG_DIR    a built daslang tree (required): natively its lib/ (the DLL build), for the
#                  web its web/output/lib (daslang's web/ build)
#   WGF_HOME       an environment variable (required): a libwgf, unpacked or a checkout's dist/.
#                  Read at the first configure and kept in the cache, so a build folder stays on
#                  the libwgf it was made with. Its cmake/wgf_app.cmake (wgf_link_libwgf) links
#                  the variant in lib/<platform>/<variant> that the compiler, CMAKE_BUILD_TYPE
#                  and WGF_HEADLESS pick; web/page.html is the pages'. Its libwgf-api.json must be
#                  the one binding/ was made from; tools/dasbinding.py --from moves the binding
#   WGF_HEADLESS   link the headless variant: without a window or GPU (the binding's test)
# An executable that links module_wgf.cpp, which names every libwgf call, links all of libwgf; a
# release links only wgf_aot.h's inline wrappers, and so only the calls its scripts make.

set(wgf_daslang_host "${CMAKE_CURRENT_LIST_DIR}")  # this folder: inside the function, the list dir is the caller's
get_filename_component(wgf_daslang_root "${CMAKE_CURRENT_LIST_DIR}/.." ABSOLUTE)  # libwgf-daslang
# generated C++ declares what it may not use
set(wgf_daslang_quiet "-Wno-unused-parameter;-Wno-unused-variable;-Wno-unused-but-set-variable;-Wno-unused-function")

set(DASLANG_DIR "" CACHE PATH "a built daslang tree")
option(WGF_HEADLESS "link the headless variant: without a window or GPU" OFF)
option(WGF_DASLANG_AOT "native: compile the scripts' AOT C++ into the dev host" ON)
option(WGF_DASLANG_STANDALONE "build <name>_release, the scripts as a standalone context" ON)
option(WGF_DASLANG_WEB_HOT "web: the dev page fetches its scripts from tools/serve_daslang.py" ON)
# builtin.das is required by every script; a daslang module a script requires joins the list
set(WGF_DASLANG_WEB_DASLIB builtin.das CACHE STRING "daslib files packed into the web dev page")

if(NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Release)
endif()

# the libwgf: WGF_HOME, from the environment at the first configure, as libwgf's templates read it
if(DEFINED ENV{WGF_HOME} AND NOT "$ENV{WGF_HOME}" STREQUAL "")
    file(TO_CMAKE_PATH "$ENV{WGF_HOME}" wgf_home_set)
    set(WGF_HOME_USED "${wgf_home_set}" CACHE INTERNAL "The libwgf this build was configured with")
endif()
if(NOT WGF_HOME_USED)
    message(FATAL_ERROR "set WGF_HOME to a libwgf: an unpacked one, or a libwgf checkout's dist/")
endif()
if(NOT EXISTS "${WGF_HOME_USED}/cmake/wgf_app.cmake")
    message(FATAL_ERROR "WGF_HOME (${WGF_HOME_USED}) doesn't have cmake/wgf_app.cmake: it isn't a libwgf, or is one "
        "older than its one-tree layout")
endif()
# libwgf's own link knowledge, at this file's scope so its functions see its settings:
# wgf_link_libwgf(<target>), and wgf_home, wgf_lib (the variant's folder), wgf_page
include("${WGF_HOME_USED}/cmake/wgf_app.cmake")

# the api_digest an libwgf-api.json records (of everything bindable, docs left out): on its first lines
function(wgf_daslang_api_digest file out)
    file(STRINGS "${file}" line LIMIT_INPUT 1024 REGEX "\"api_digest\"")
    string(REGEX MATCH "\"api_digest\": *\"([0-9a-f]+)\"" found "${line}")
    set(${out} "${CMAKE_MATCH_1}" PARENT_SCOPE)
endfunction()

# WGF_HOME's libwgf: this build's variant staged, and its API the one binding/ was made from
function(wgf_daslang_check_libwgf name)
    if(NOT EXISTS "${wgf_lib}/libwgf.a")
        message(FATAL_ERROR "${name}: ${wgf_home} doesn't have libwgf ${wgf_platform}-${wgf_variant} ("
            "${wgf_lib}/libwgf.a is missing): from a checkout, libwgf's tools/stage_variant.py ${wgf_platform}-${wgf_variant}")
    endif()
    wgf_daslang_api_digest("${wgf_home}/libwgf-api.json" staged_digest)
    wgf_daslang_api_digest("${wgf_daslang_root}/binding/libwgf-api.json" binding_digest)
    if(NOT staged_digest STREQUAL binding_digest)
        message(FATAL_ERROR "${name}: the libwgf's API (${staged_digest}) isn't the binding's "
            "(${binding_digest}): run ${wgf_daslang_root}/tools/dasbinding.py --from ${wgf_home}")
    endif()
endfunction()

# libwgf's THIRD_PARTY_NOTICES.md, which an application ships, copied into each of the folders after
# <name> at each build as libwgf-THIRD_PARTY_NOTICES.md, as wgf_app copies it beside a C application
function(wgf_daslang_notices name)
    set(copies)
    foreach(dir IN LISTS ARGN)
        list(APPEND copies COMMAND "${CMAKE_COMMAND}" -E make_directory "${dir}"
            COMMAND "${CMAKE_COMMAND}" -E copy_if_different "${wgf_home}/THIRD_PARTY_NOTICES.md"
                "${dir}/libwgf-THIRD_PARTY_NOTICES.md")
    endforeach()
    add_custom_target(${name}_notices ALL ${copies} COMMENT "${name}: libwgf's notices" VERBATIM)
endfunction()

# MsQuic beside native <target> at each build, if it makes a WebTransport session (libwgf's
# wgf_msquic.cmake decides, and removes a copy one no longer requires), as wgf_app does for a C application
function(wgf_daslang_msquic target)
    if(WIN32)
        set(msquic "${wgf_lib}/msquic.dll")
    else()
        set(msquic "${wgf_lib}/libmsquic.so")
    endif()
    add_custom_command(TARGET ${target} POST_BUILD
        COMMAND "${CMAKE_COMMAND}" "-DWGF_MSQUIC_APP=$<TARGET_FILE:${target}>" "-DWGF_MSQUIC_LIBRARY=${msquic}"
            -P "${wgf_home}/cmake/wgf_msquic.cmake"
        VERBATIM)
endfunction()

# the settings every target shares, which must match how the daslang tree was built
function(wgf_daslang_settings target)
    set_target_properties(${target} PROPERTIES CXX_STANDARD 17 CXX_STANDARD_REQUIRED ON CXX_EXTENSIONS ON)
    target_compile_definitions(${target} PRIVATE DAS_ENABLE_DYN_INCLUDES=1 DAS_FUSION=2 DAS_NO_ASSERTIONS
        WGF_DASLANG_DIR="${DASLANG_DIR}")
    target_compile_options(${target} PRIVATE -fno-rtti -fno-strict-aliasing -fwrapv
        -Wno-invalid-offsetof -Wno-ignored-attributes)
    if(EMSCRIPTEN)
        set(gen_include "${DASLANG_DIR}/web/cmake_temp/daslang_src/include")
        target_compile_definitions(${target} PRIVATE DAS_ENABLE_EXCEPTIONS SIZE_OF_VOID_P=4)
        target_compile_options(${target} PRIVATE -msimd128 -mnontrapping-fptoint -fwasm-exceptions
            -sWASM_LEGACY_EXCEPTIONS=0 -flto)  # bitcode, as libwgf's release and daslang's size-built runtime are
        target_link_options(${target} PRIVATE -msimd128 -mnontrapping-fptoint -fwasm-exceptions
            -sWASM_LEGACY_EXCEPTIONS=0 -sMIN_WEBGL_VERSION=2 -sMAX_WEBGL_VERSION=2
            -sALLOW_MEMORY_GROWTH=1 -sSTACK_SIZE=4MB)
    else()
        set(gen_include "${DASLANG_DIR}/build/include")
    endif()
    target_include_directories(${target} PRIVATE "${wgf_daslang_host}" "${wgf_daslang_root}/binding"
        "${DASLANG_DIR}/include" "${gen_include}" "${DASLANG_DIR}/3rdparty/fmt/include" "${wgf_home}/include")
endfunction()

# a host with the compiler in it (the dev host, or the generator): libwgf, the wgf and
# wgf_runtime modules, and daslang whole
function(wgf_daslang_compiler_host target)
    add_executable(${target} "${wgf_daslang_host}/main.cpp" "${wgf_daslang_host}/module_runtime.cpp")
    wgf_daslang_with_compiler(${target})
endfunction()

# <target> built with the wgf module and linked with libwgf and daslang whole, compiler and all
function(wgf_daslang_with_compiler target)
    target_sources(${target} PRIVATE "${wgf_daslang_root}/binding/module_wgf.cpp")
    wgf_daslang_settings(${target})
    if(EMSCRIPTEN)
        # not wgf_link_libwgf: its release flags (Closure, a browser's environments alone) are a
        # page's, and these are the dev page, which keeps FS, and the generator, which runs on node
        set(lib "${DASLANG_DIR}/web/output/lib")
        target_link_libraries(${target} PRIVATE "${wgf_lib}/libwgf.a" "${lib}/liblibDaScript.a"
            "${lib}/liblibDaScript_runtime.a" "${lib}/liblibUriParser.a")
    else()
        target_compile_definitions(${target} PRIVATE DAS_ENABLE_DLL=1 DAS_MOD_EXPORTS SIZE_OF_VOID_P=8)
        wgf_link_libwgf(${target})
        target_link_libraries(${target} PRIVATE "${DASLANG_DIR}/lib/liblibDaScriptDyn.so"
            "${DASLANG_DIR}/lib/liblibDaScriptDyn_runtime.so")
        set_target_properties(${target} PROPERTIES BUILD_RPATH "${DASLANG_DIR}/lib")
        wgf_daslang_msquic(${target})
    endif()
endfunction()

# a standalone release of app <name>: <target>, linked with the daslang runtime archive
# <runtime>; on the web, into the build's <dir>/ folder
function(wgf_daslang_release name target runtime dir)
    set(ctx "${CMAKE_CURRENT_BINARY_DIR}/standalone")
    # without module_wgf.cpp: neither module is registered (both are registryFreeAtRuntime), and the
    # context calls libwgf directly or through wgf_aot.h's inline wrappers
    add_executable(${target} "${wgf_daslang_host}/release_main.cpp" "${wgf_daslang_host}/module_runtime.cpp"
        "${ctx}/main.das.cpp")
    wgf_link_libwgf(${target})  # first: the settings' web stack size, daslang's, comes after its own
    wgf_daslang_settings(${target})
    target_include_directories(${target} PRIVATE "${ctx}")
    set_source_files_properties("${ctx}/main.das.cpp" PROPERTIES COMPILE_OPTIONS "${wgf_daslang_quiet}")
    if(EMSCRIPTEN)
        target_link_libraries(${target} PRIVATE "${DASLANG_DIR}/web/output/lib/${runtime}")
        # the size-built runtime leaves these out, and what links it must agree: allocation
        # tracking changes the heap classes' layout, so a mismatch links and then misbehaves
        target_compile_definitions(${target} PRIVATE DAS_HEAP_REPORT=0 DAS_TRACK_ALLOCATIONS=0
            DAS_ENABLE_STACK_WALK=0)
        target_link_options(${target} PRIVATE -sEXPORTED_RUNTIME_METHODS=stackSave,stackRestore
            -Oz --closure=1)  # shipping: the final link for size, the JS loader minified
        set(release "${CMAKE_CURRENT_BINARY_DIR}/${dir}")
        set_target_properties(${target} PROPERTIES SUFFIX ".js" RUNTIME_OUTPUT_DIRECTORY "${release}")
        set(WGF_EXAMPLE ${target})
        configure_file("${wgf_page}" "${release}/index.html" @ONLY)
    else()
        target_compile_definitions(${target} PRIVATE SIZE_OF_VOID_P=8)  # daslang's static runtime
        target_link_libraries(${target} PRIVATE "${DASLANG_DIR}/lib/${runtime}")
        add_custom_command(TARGET ${target} POST_BUILD COMMAND ${CMAKE_STRIP} "$<TARGET_FILE:${target}>"
            COMMENT "${name}: strip the release" VERBATIM)
        wgf_daslang_msquic(${target})
    endif()
endfunction()

function(wgf_daslang_app name)
    cmake_parse_arguments(PARSE_ARGV 1 arg "" "SCRIPTS;ASSETS" "")
    if(NOT DASLANG_DIR)
        message(FATAL_ERROR "${name}: set DASLANG_DIR to a built daslang tree")
    endif()
    if(EMSCRIPTEN AND NOT EXISTS "${DASLANG_DIR}/web/output/lib/liblibDaScript.a")
        message(FATAL_ERROR "${name}: ${DASLANG_DIR}/web/output/lib doesn't have a daslang web build")
    elseif(EMSCRIPTEN AND WGF_DASLANG_STANDALONE
            AND NOT EXISTS "${DASLANG_DIR}/web/output/lib/liblibDaScript_runtime_small_lto.a")
        message(FATAL_ERROR "${name}: daslang's web build doesn't have a size-built runtime "
            "(liblibDaScript_runtime_small_lto.a): build its target libDaScript_runtime_small_lto")
    elseif(NOT EMSCRIPTEN AND NOT EXISTS "${DASLANG_DIR}/lib/liblibDaScriptDyn.so")
        message(FATAL_ERROR "${name}: ${DASLANG_DIR}/lib doesn't have a daslang build")
    endif()
    wgf_daslang_check_libwgf(${name})
    get_filename_component(scripts "${arg_SCRIPTS}" ABSOLUTE)
    if(NOT EXISTS "${scripts}/main.das")
        message(FATAL_ERROR "${name}: ${scripts}/main.das is missing")
    endif()
    file(GLOB_RECURSE script_files CONFIGURE_DEPENDS "${scripts}/*.das")
    # where the executables are: the build folder natively, web/ and web-release/ for the web
    if(EMSCRIPTEN)
        set(beside "${CMAKE_CURRENT_BINARY_DIR}/web")
        if(WGF_DASLANG_STANDALONE)
            list(APPEND beside "${CMAKE_CURRENT_BINARY_DIR}/web-release")
        endif()
    else()
        set(beside "${CMAKE_CURRENT_BINARY_DIR}")
    endif()
    wgf_daslang_notices(${name} ${beside})
    if(arg_ASSETS)
        get_filename_component(assets "${arg_ASSETS}" ABSOLUTE)
        set(copies)
        foreach(dir IN LISTS beside)
            list(APPEND copies COMMAND "${CMAKE_COMMAND}" -E copy_directory "${assets}" "${dir}/assets")
        endforeach()
        add_custom_target(${name}_assets ALL ${copies} COMMENT "${name}: its assets" VERBATIM)
    endif()

    # ---- the dev host ----
    wgf_daslang_compiler_host(${name})
    if(EMSCRIPTEN)
        target_compile_definitions(${name} PRIVATE WGF_DASLANG_SCRIPT="/scripts/main.das")
        target_link_options(${name} PRIVATE -sEXPORTED_RUNTIME_METHODS=stackSave,stackRestore,FS)
        foreach(f IN LISTS WGF_DASLANG_WEB_DASLIB)
            target_link_options(${name} PRIVATE "SHELL:--embed-file ${DASLANG_DIR}/daslib/${f}@/daslib/${f}")
            set_property(TARGET ${name} APPEND PROPERTY LINK_DEPENDS "${DASLANG_DIR}/daslib/${f}")
        endforeach()
        if(WGF_DASLANG_WEB_HOT)
            # the page doesn't pack any scripts: it fetches them before main runs, so a script edit
            # never relinks it
            target_compile_definitions(${name} PRIVATE WGF_DASLANG_WEB_HOT=1)
            target_link_options(${name} PRIVATE "SHELL:--pre-js ${wgf_daslang_host}/web_hot.js")
            set_property(TARGET ${name} APPEND PROPERTY LINK_DEPENDS "${wgf_daslang_host}/web_hot.js")
        else()
            target_link_options(${name} PRIVATE "SHELL:--embed-file ${scripts}@/scripts")
            set_property(TARGET ${name} APPEND PROPERTY LINK_DEPENDS ${script_files})
        endif()
        set(web "${CMAKE_CURRENT_BINARY_DIR}/web")
        set_target_properties(${name} PROPERTIES SUFFIX ".js" RUNTIME_OUTPUT_DIRECTORY "${web}")
        set(WGF_EXAMPLE ${name})
        configure_file("${wgf_page}" "${web}/index.html" @ONLY)
    else()
        target_compile_definitions(${name} PRIVATE WGF_DASLANG_SCRIPT="${scripts}/main.das")
        if(WGF_DASLANG_AOT)
            # each script's C++, matched to its functions by hash: an edited function runs
            # interpreted until the next build
            wgf_daslang_compiler_host(${name}_aotgen)
            target_compile_definitions(${name}_aotgen PRIVATE WGF_DASLANG_SCRIPT="${scripts}/main.das")
            set(aot_outputs)
            foreach(script IN LISTS script_files)
                file(RELATIVE_PATH rel "${scripts}" "${script}")
                set(out "${CMAKE_CURRENT_BINARY_DIR}/aot/${rel}.cpp")
                set(mode)
                if(NOT rel STREQUAL "main.das")
                    set(mode --lib)  # a module main.das requires
                endif()
                add_custom_command(OUTPUT "${out}"
                    COMMAND ${name}_aotgen --aot ${mode} "${script}" "${out}"
                    DEPENDS ${name}_aotgen ${script_files} "${DASLANG_DIR}/daslib/aot_cpp.das"
                    COMMENT "${name}: AOT of ${rel}" VERBATIM)
                list(APPEND aot_outputs "${out}")
            endforeach()
            target_sources(${name} PRIVATE ${aot_outputs})
            target_compile_definitions(${name} PRIVATE WGF_DASLANG_AOT=1)
            set_source_files_properties(${aot_outputs} PROPERTIES COMPILE_OPTIONS "${wgf_daslang_quiet}")
        endif()
    endif()

    # ---- the release: a standalone context ----
    if(NOT WGF_DASLANG_STANDALONE)
        return()
    endif()
    if(NOT TARGET ${name}_aotgen)
        wgf_daslang_compiler_host(${name}_aotgen)
        target_compile_definitions(${name}_aotgen PRIVATE WGF_DASLANG_SCRIPT="${scripts}/main.das")
    endif()
    if(EMSCRIPTEN)
        # the generator for wasm32, run under node (the toolchain's emulator) on the real files
        target_compile_definitions(${name}_aotgen PRIVATE WGF_DASLANG_NODE_TOOLS=1)
        target_link_options(${name}_aotgen PRIVATE -sENVIRONMENT=node -sNODERAWFS=1 -sEXIT_RUNTIME=1
            -sEXPORTED_RUNTIME_METHODS=stackSave,stackRestore)
        set_target_properties(${name}_aotgen PROPERTIES SUFFIX ".cjs")
    endif()
    set(ctx "${CMAKE_CURRENT_BINARY_DIR}/standalone")
    add_custom_command(OUTPUT "${ctx}/main.das.h" "${ctx}/main.das.cpp"
        COMMAND ${CMAKE_COMMAND} -E make_directory "${ctx}"  # the generator doesn't make the folder (under node)
        COMMAND ${name}_aotgen --tool "${DASLANG_DIR}/utils/aot/main.das" -ctx "${scripts}/main.das" "${ctx}/"
        DEPENDS ${name}_aotgen ${script_files} "${DASLANG_DIR}/utils/aot/main.das"
            "${DASLANG_DIR}/daslib/aot_cpp.das" "${DASLANG_DIR}/daslib/aot_standalone.das"
        COMMENT "${name}: the scripts as a standalone context" VERBATIM)
    if(EMSCRIPTEN)
        wgf_daslang_release(${name} ${name}_release liblibDaScript_runtime_small_lto.a web-release)
        target_link_options(${name}_release PRIVATE -flto)
    else()
        wgf_daslang_release(${name} ${name}_release liblibDaScript_runtime.a "")
    endif()
endfunction()
