import pstats
import sys

def get_and_print_individual_stats(profile_path: str, top_functions_to_show=20) -> pstats.Stats:
    """Print individual profile stats for a single profile file."""
    print("="*80)
    print(f"PROFILE: {profile_path}")
    print("="*80)
    stats = pstats.Stats(profile_path)
    stats.strip_dirs()
    stats.sort_stats('cumulative')
    stats.print_stats(top_functions_to_show)

    return stats

def compare_profiles(profile1_path: str, profile2_path: str) -> None:
    """Compare two cProfile results and show key differences."""
    
    top_functions_to_show = 30

    stats1 = get_and_print_individual_stats(profile1_path, top_functions_to_show)
    stats2 = get_and_print_individual_stats(profile2_path, top_functions_to_show)
    
    # Get total times
    total1 = stats1.total_tt
    total2 = stats2.total_tt
    
    print("\n" + "="*80)
    print("COMPARISON SUMMARY")
    print("="*80)
    print(f"Profile 1 total time: {total1:.3f}s")
    print(f"Profile 2 total time: {total2:.3f}s")
    difference = total2 - total1
    percentage_change = (difference / total1) * 100 if total1 > 0 else float('inf')
    print(f"Difference: {difference:.3f}s ({percentage_change:.1f}% {'slower' if total2 > total1 else 'faster'})")

    print("\n" + "="*80)
    print(f"KEY FUNCTION COMPARISON (Top {top_functions_to_show} by cumulative time)")
    print("="*80)
    
    # Build a unified list of all functions from both profiles
    all_functions = {}
    
    # Collect from profile 1
    for key, value in stats1.stats.items():
        func_id = (key[0], key[2])  # (filename, function_name)
        if func_id not in all_functions:
            all_functions[func_id] = {'time1': 0, 'time2': 0}
        all_functions[func_id]['time1'] += value[3]  # cumulative time
    
    # Collect from profile 2
    for key, value in stats2.stats.items():
        func_id = (key[0], key[2])  # (filename, function_name)
        if func_id not in all_functions:
            all_functions[func_id] = {'time1': 0, 'time2': 0}
        all_functions[func_id]['time2'] += value[3]  # cumulative time
    
    # Sort by max time in either profile
    sorted_functions = sorted(
        all_functions.items(),
        key=lambda x: max(x[1]['time1'], x[1]['time2']),
        reverse=True
    )
    
    print(f"{'Function':<60} {'Profile 1 (s)':<15} {'Profile 2 (s)':<15} {'Diff':<15}")
    print("-" * 105)
    
    # Show top functions
    for (filename, function_name), times in sorted_functions[:top_functions_to_show]:
        time1 = times['time1']
        time2 = times['time2']
        func_display = f"{filename}({function_name})"
        
        if time1 > 0 and time2 > 0:
            time_difference = time2 - time1
            percentage_difference = ((time2/time1 - 1) * 100) if time1 > 0 else 0
            print(f"{func_display:<60} {time1:<15.4f} {time2:<15.4f} {time_difference:>+8.4f}s ({percentage_difference:>+6.1f}%)")
        elif time1 > 0:
            print(f"{func_display:<60} {time1:<15.4f} {'N/A':<15} {'removed'}")
        elif time2 > 0:
            print(f"{func_display:<60} {'N/A':<15} {time2:<15.4f} {'added'}")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python compare_profiles.py <profile1.prof> <profile2.prof>")
        sys.exit(1)
    
    compare_profiles(sys.argv[1], sys.argv[2])
