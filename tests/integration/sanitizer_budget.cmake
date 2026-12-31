# Use only the independent tiny CLI runs. Keep the warm-up out of the
# median, but allow any of the four runs to identify a large Linux image.
function(sanitizer_startup out_resident out_extra system warmup)
    set(samples ${ARGN})
    list(SORT samples COMPARE NATURAL)
    list(GET samples 1 resident)
    list(GET samples 2 high)
    set(mib 1048576)
    math(EXPR large "120 * ${mib}")
    if(system STREQUAL "Linux" AND (warmup GREATER_EQUAL large OR high GREATER_EQUAL large))
        # GCC 13/15 post-parse RSS: 126-132 MiB cold, 191-202 MiB warm.
        # Even three more cold launches cannot predict the next process.
        # Bound the estimate by the measured warm range, never by the
        # outcome of a budgeted command or the long-label workloads.
        math(EXPR floor "191 * ${mib}")
        math(EXPR ceiling "202 * ${mib}")
        if(resident LESS floor)
            set(resident ${floor})
        elseif(resident GREATER ceiling)
            set(resident ${ceiling})
        endif()
    endif()
    # Leave at least 12 MiB charged to the native process. Round down.
    math(EXPR extra "${resident} / ${mib} - 12")
    if(extra LESS 0)
        set(extra 0)
    endif()
    set(${out_resident} ${resident} PARENT_SCOPE)
    set(${out_extra} ${extra} PARENT_SCOPE)
endfunction()

# Only the two saved-path refusals need to decode a multi-MiB record
# before testing the component reservation. For the large Linux image
# (191 - 12 MiB or more), allow for a warm launch after cold probes.
function(saved_path_limit out system extra record_bytes)
    math(EXPR limit "96 + ${extra}")
    if(system STREQUAL "Linux" AND extra GREATER_EQUAL 179)
        # Invert input_byte_limit at a 202 MiB loading baseline, including
        # the live paths. Round up only the complete record's 24x charge.
        math(EXPR required "202 + 16 + (24 * ${record_bytes} + 1048575) / 1048576")
        if(required GREATER 286) # 96 MiB plus the maximum 190 MiB adjustment
            message(FATAL_ERROR "Saved record of ${record_bytes} bytes exceeds the calibrated loading allowance")
        elseif(required GREATER limit)
            set(limit ${required})
        endif()
    endif()
    set(${out} ${limit} PARENT_SCOPE)
endfunction()
