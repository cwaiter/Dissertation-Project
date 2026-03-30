TO RUN PROJECT:
pip install NetworkX
pip install matplotlib
TO CHANGE TRACK SIZES ADJUST pieces IN track_layoutv3.py
TO RUN, UNCOMMENT main(pieces)

For profiling:
pip3 install snakeviz
To run the code with the profiler attached
python -m cProfile -o <Path where you want to save results file>/<filename>.dat -m <python file to profile>
To view results
python -m snakeviz <Path where you want to save results file>/<filename>.dat

These are combined into a .bat file for ease of use, called profile_and_view.bat. Pass in the path you want to save the .dat file to, and run it in windows cmd