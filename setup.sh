

(
    set -e

    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    BUILD_DIR="$SCRIPT_DIR/bld"

    echo Setup python environment...
    python3 -m venv "$SCRIPT_DIR/.venv"
    source "$SCRIPT_DIR/.venv/bin/activate"
    export PYTHONPATH="$BUILD_DIR:$PYTHONPATH"
    pip install protobuf > /dev/null
    pip install pybind11 > /dev/null
    
    echo Build python library...
    cmake -S "$SCRIPT_DIR" -B "$BUILD_DIR" > /dev/null
    pushd $BUILD_DIR > /dev/null
    make > /dev/null

    echo Run tests...
    make test > /dev/null

    echo Creating wheel...
    make wheel > /dev/null
    echo Done! Wheel can be found here:
    echo "   " "$SCRIPT_DIR"/dist/*.whl

    popd > /dev/null

)