import sys
import argparse
import polars as pl
from round_robin import round_robin

pl.Config.set_tbl_hide_dataframe_shape(True)
pl.Config.set_tbl_hide_column_data_types(True)

def create_dataframe_from_inputs():
    df = pl.DataFrame(
        {
            'process': [],
            'burst_time': [],
            'priority': []
        },
        schema = {'process': pl.Int64, 'burst_time': pl.Int64, 'priority': pl.Int64}
    )
    process = 1

    print("Enter burst time for each process (N for skip or finish):")
    while True:

        burst_time = input(f'P[{process}] (Burst Time): ').lower()
        if burst_time == 'n':
            break
        priority = input(f'P[{process}] (Priority): ').lower()
        if priority == 'n':
            break
        try:
            burst_time = int(burst_time)
            priority = int(priority)
            df = df.vstack(pl.DataFrame({
                'process': [process],
                'burst_time': [burst_time],
                'priority': [priority]
            }))

        except ValueError:
            raise ValueError("Invalid input. Please enter an integer value.")

        process += 1

    return df

def print_results(data: dict):
    print(data['table'])
    for chart in data['gantt_chart']:
        print(chart["top"])
        print(chart["middle"])
        print(chart["bottom"])
        print(chart["numbers"])
    print(f"Average Wait Time (AWT): {data['avg_wait_time']:1.1f}ms")
    print(f"Average Turnaround Time (ATAT): {data['avg_turnaround_time']:1.1f}ms")

def main():
    parser = argparse.ArgumentParser(
        prog='schedule',
        description="Round Robin with Priority CPU Scheduling Simulation"
    )
    parser.add_argument(
        '-i', '--input',
        type=str,
        help="Path to the input CSV file"
    )
    parser.add_argument(
        '-tq', '--quantum',
        type=float,
        help="Time quantum for the Round Robin scheduling"
    )

    args = parser.parse_args()

    if not len(sys.argv) > 1:
        parser.print_help()
        sys.exit(1)
    if not args.quantum:
        print("Time quantum is required. Use -tq or --quantum to specify it.")
        sys.exit(1)
    if not args.input:
        df = create_dataframe_from_inputs()
        print_results(round_robin(df, args.quantum))
    else:
        try:
            df = pl.read_csv(args.input)
            print_results(round_robin(df, args.quantum))
        except Exception as e:
            print("Error reading the input CSV file.")
            print(e)

if __name__ == '__main__':
    main()