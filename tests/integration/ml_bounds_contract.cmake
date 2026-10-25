set(data "${CMAKE_CURRENT_LIST_DIR}/../fixtures/ml_bounds")
execute_process(COMMAND "${AIOI_EXECUTABLE}" infer
    --species-tree "${data}/species.nwk" --gene-tree "${data}/gene.nwk"
    --alignment "${data}/alignment.fasta" --mapping "${data}/mapping.tsv"
    --datatype dna --model GTR+G4 --parameter-mode ml --reconciliation DTLX
    --x-rate auto --root-search all --root-support off --topology-moves spr
    --spr-radius 5 --candidate-refinements 24 --max-evaluations 499971
    --max-rounds 100 --threads 1 --seed 0
    RESULT_VARIABLE code OUTPUT_VARIABLE output ERROR_VARIABLE error TIMEOUT 60)
if(NOT "${code}" STREQUAL "0")
    message(FATAL_ERROR "Internally fitted ML state failed reconstruction: ${code}\n${error}")
endif()
string(JSON feasible GET "${output}" scores feasible)
string(JSON status GET "${output}" status)
if(NOT feasible OR NOT status STREQUAL "success")
    message(FATAL_ERROR "Boundary regression did not return verified feasible inference")
endif()
foreach(axis RANGE 0 5)
    string(JSON rate GET "${output}" model exchangeabilities ${axis})
    if(rate LESS 0.0001 OR rate GREATER 10000)
        message(FATAL_ERROR "Fitted exchangeability escaped its strict bounds: ${rate}")
    endif()
endforeach()
