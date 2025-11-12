TO RUN PROJECT:
Open the V4 folder in vscode and ensure you are on windows and the default terminal is CMD. Then press F5 to run and debug with the pre-made launch.json. This will install all packages needed, then run the code.

For profiling:
pip3 install snakeviz
To run the code with the profiler attached
python -m cProfile -o <Path where you want to save results file>/<filename>.dat -m <python file to profile>
To view results
python -m snakeviz <Path where you want to save results file>/<filename>.dat

These are combined into a .bat file for ease of use, called profile_and_view.bat. Pass in the path you want to save the .dat file to, and run it in windows cmd