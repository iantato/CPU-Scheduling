from os import get_terminal_size
import polars as pl

def gantt_chart(df: pl.DataFrame):
    chart_template = {
        "top":    "┌",
        "middle": "│",
        "bottom": "└",
        "numbers": ""
    }
    charts = list([chart_template.copy()])

    scale = 5
    columns, lines = get_terminal_size()

    for p, wt, tat in df.iter_rows():
        label = f'P{p}'
        width = max(len(label) + len(f'{wt:.1f}'), int(round((tat - wt) * scale)))
        width = min(width, columns - 50)
        if len(charts[-1]["top"]) + width + 1 > columns:
            charts[-1]["top"] = charts[-1]["top"][:-1] + "┐"
            charts[-1]["bottom"] = charts[-1]["bottom"][:-1] + "┘"

            charts.append(chart_template.copy())

        charts[-1]["top"] += '─' * width + '┬'
        charts[-1]["middle"] += label.center(width) + '│'
        charts[-1]["bottom"] += '─' * width + '┴'
        charts[-1]["numbers"] += f"{wt:.1f}".ljust(width + 1)
    else:
        charts[-1]["top"] = charts[-1]["top"][:-1] + "┐"
        charts[-1]["bottom"] = charts[-1]["bottom"][:-1] + "┘"
        charts[-1]["numbers"] += f"{tat:.1f}".rjust(0)

    return charts

def store_process(process: int, wait_time: float, turnaround_time: float):
    process = pl.DataFrame(
        {
            'process': [process],
            'wait_time': [wait_time],
            'turnaround_time': [turnaround_time]
        },
        schema={'process': pl.Int32, 'wait_time': pl.Float64, 'turnaround_time': pl.Float64}
    )

    return process

def calc_avg(df: pl.DataFrame):
    p, awt, atat = df.group_by('process').max().mean().row(0)
    return (awt, atat)

def round_robin(df: pl.DataFrame, tq: float):
    total = 0
    process_logs = pl.DataFrame(
        {
            'process': [],
            'wait_time': [],
            'turnaround_time': []
        },
        schema={'process': pl.Int32, 'wait_time': pl.Float64, 'turnaround_time': pl.Float64}
    )

    df = df.with_columns([
        (pl.col('burst_time') / tq).alias('iter')
    ])

    for i in df['priority'].unique().to_list():
        robin = df.filter(pl.col('priority') == i).with_row_index()
        past_process = -1

        while robin['iter'].sum() > 0:
            for j in range(robin.shape[0]):
                if robin[j, 'iter'] == 0:
                    continue

                if robin[j, 'iter'] < 1:
                    robin[j, 'iter'] = 0
                    total += robin[j, 'burst_time'] % tq
                    if past_process != robin[j, 'process']:
                        process = store_process(robin[j, 'process'], total - (robin[j, 'burst_time'] % tq), total)
                    else:
                        last = process_logs.tail(1)
                        process = store_process(robin[j, 'process'],
                                                min(last['wait_time'].item(), total - (robin[j, 'burst_time'] % tq)),
                                                max(last['turnaround_time'].item(), total))
                        process_logs = process_logs.select(pl.all().slice(0, pl.len() - 1))
                    past_process = robin[j, 'process']
                else:
                    total += tq
                    robin[j, 'iter'] -= 1
                    if past_process != robin[j, 'process']:
                        process = store_process(robin[j, 'process'], total - tq, total)
                    else:
                        last = process_logs.tail(1)
                        process = store_process(robin[j, 'process'],
                                                min(last['wait_time'].item(), total - (robin[j, 'burst_time'] % tq)),
                                                max(last['turnaround_time'].item(), total))
                        process_logs = process_logs.select(pl.all().slice(0, pl.len() - 1))
                    past_process = robin[j, 'process']


                process_logs = process_logs.vstack(process)

    awt, atat = calc_avg(process_logs)

    return {
        "table": df.select('process', 'burst_time', 'priority'),
        "gantt_chart": gantt_chart(process_logs),
        "avg_wait_time": awt,
        "avg_turnaround_time": atat
    }