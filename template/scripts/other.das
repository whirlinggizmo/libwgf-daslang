options gen2
module other

// A module main.das requires. A script it requires names itself with `module <name>`: without
// that line daslang writes no AOT C++ for its functions, and they run interpreted.
