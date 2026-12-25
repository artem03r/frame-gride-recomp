set(_fg_port_args
  TITLE "Frame Gride"
  OUTPUT_NAME frame-gride-recomp
  SOURCES
    ${PROJECT_SOURCE_DIR}/src/framegride.cpp
)

# Optional branding and frontend assets; guarded so configure remains valid before assets land.
if(EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/icon.png")
  list(APPEND _fg_port_args ICON "${CMAKE_CURRENT_SOURCE_DIR}/icon.png")
endif()
if(EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/icon.ico")
  list(APPEND _fg_port_args ICON_ICO "${CMAKE_CURRENT_SOURCE_DIR}/icon.ico")
endif()
if(IS_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/launcher")
  list(APPEND _fg_port_args LAUNCHER_DIR "${CMAKE_CURRENT_SOURCE_DIR}/launcher")
endif()

dreamcomp_add_port(framegride ${_fg_port_args})

find_package(Python3 COMPONENTS Interpreter QUIET)
if(Python3_Interpreter_FOUND AND EXISTS "${PROJECT_SOURCE_DIR}/tools/build_en_ui.py")
  add_custom_command(TARGET framegride_boot POST_BUILD
    COMMAND "${Python3_EXECUTABLE}" "${PROJECT_SOURCE_DIR}/tools/build_en_ui.py"
            --out "$<TARGET_FILE_DIR:framegride_boot>/translations/en_ui"
    COMMENT "Generating clean-room English UI texture replacements"
  )
endif()
