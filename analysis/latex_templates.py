"""LaTeX template definitions and rendering helpers for benchmark charts."""

from string import Template

DOCUMENT_PREAMBLE = r"""\documentclass[leqno,11pt]{article}

\usepackage{graphicx}
\usepackage{subcaption}
\usepackage[margin=1in]{geometry}
\usepackage{float}
\usepackage{hyperref}
\usepackage{cleveref}
\usepackage{booktabs}
\usepackage{longtable}
\usepackage{csvsimple}

\csvset{respect underscore}

\newcommand{\importcsv}[1]{{\scriptsize\setlength{\tabcolsep}{3pt}\csvautobooklongtable{#1}}}

\hypersetup{
  colorlinks=true,
  linkcolor=red,
  filecolor=magenta,
  urlcolor=blue,
}

\graphicspath{{./}{../charts/}{../../analysis/charts/}}

\title{Benchmark Evaluation Charts}
\author{Standalone Figure Compilation}
\date{\today}

\begin{document}

\maketitle

\tableofcontents
\clearpage
"""

DOCUMENT_POSTAMBLE = r"""\end{document}
"""

SECTION_TITLES = {
    'tuple': 'Tuple Flattening',
    'con': r'\texttt{ConApp} Flattening',
    'aos': 'AoS Flattening',
    'soa': 'SoA Flattening',
}

MLTON_CAPTIONS = {
    'tuple': r'Relative performance for with- vs without-\texttt{CallFlatten} on the MLton benchmark suite.',
    'con': r'Relative performance for with- vs without-\texttt{CallFlatten}, applied to \texttt{ConApp} on the MLton benchmark suite.',
    'aos': r'Relative performance for with- vs without-\texttt{ShallowFlatten}, using the AoS transformation on the MLton benchmark suite.',
    'soa': r'Relative performance for with- vs without-\texttt{ShallowFlatten}, using the SoA transformation on the MLton benchmark suite.',
}

PARALLEL_MLTON_CAPTIONS = {
    'tuple': r'Relative performance for with- vs without-\texttt{CallFlatten}, applied to tuple constructors on the \texttt{parallel-ml-bench} benchmark suite.',
    'con': r'Relative performance for with- vs without-\texttt{CallFlatten}, applied to \texttt{ConApp} on the \texttt{parallel-ml-bench} benchmark suite.',
    'aos': r'Relative performance for with- vs without-\texttt{ShallowFlatten}, using the AoS transformation on the \texttt{parallel-ml-bench} benchmark suite.',
    'soa': r'Relative performance for with- vs without-\texttt{ShallowFlatten}, using the SoA transformation on the \texttt{parallel-ml-bench} benchmark suite.',
}

PARALLEL_MPL_CAPTIONS = {
    'tuple': r'Relative performance for with- vs without-\texttt{CallFlatten}, applied to tuple constructors on the \texttt{parallel-ml-bench} benchmark suite, for the MPL compiler, at a variety of core counts.',
    'con': r'Relative performance for with- vs without-\texttt{CallFlatten}, applied to \texttt{ConApp} on the \texttt{parallel-ml-bench} benchmark suite, for the MPL compiler, at a variety of core counts.',
    'aos': r'Relative performance for with- vs without-\texttt{ShallowFlatten}, using the AoS transformation on the \texttt{parallel-ml-bench} benchmark suite, for the MPL compiler, at a variety of core counts.',
    'soa': r'Relative performance for with- vs without-\texttt{ShallowFlatten}, using the SoA transformation on the \texttt{parallel-ml-bench} benchmark suite, for the MPL compiler, at a variety of core counts.',
}

MLTON_SUBSECTION_TEMPLATE = r"""\subsection{MLton Benchmarks (${test_type})}

\begin{figure}[H]
  \centering
  \begin{subfigure}[b]{0.32\textwidth}
    \centering
    \includegraphics[width=\textwidth]{${t}_mlton_run_mlton_vs_mlton.pdf}
    \caption{Run time}
    \label{fig:${t}_mlton_run_mlton_vs_mlton}
  \end{subfigure}
  \hfill
  \begin{subfigure}[b]{0.32\textwidth}
    \centering
    \includegraphics[width=\textwidth]{${t}_mlton_compile_mlton_vs_mlton.pdf}
    \caption{Compile time}
    \label{fig:${t}_mlton_compile_mlton_vs_mlton}
  \end{subfigure}
  \hfill
  \begin{subfigure}[b]{0.32\textwidth}
    \centering
    \includegraphics[width=\textwidth]{${t}_mlton_size_mlton_vs_mlton.pdf}
    \caption{Binary size}
    \label{fig:${t}_mlton_size_mlton_vs_mlton}
  \end{subfigure}
  \caption{${caption}}
  \label{fig:${t}_mlton}
\end{figure}
"""

PARALLEL_BENCH_MLTON_SUBSECTION_TEMPLATE = r"""\subsection{\texttt{parallel-ml-bench}: MLton vs MLton (${test_type})}

\begin{figure}[H]
  \centering
  \begin{subfigure}[b]{0.48\textwidth}
    \centering
    \includegraphics[width=\textwidth]{${t}_parallel_bench_run_mlton_vs_mlton.pdf}
    \caption{Run time}
    \label{fig:${t}_parallel_bench_run_mlton_vs_mlton}
  \end{subfigure}
  \hfill
  \begin{subfigure}[b]{0.48\textwidth}
    \centering
    \includegraphics[width=\textwidth]{${t}_parallel_bench_size_mlton_vs_mlton.pdf}
    \caption{Binary size}
    \label{fig:${t}_parallel_bench_size_mlton_vs_mlton}
  \end{subfigure}
  \caption{${caption}}
  \label{fig:${t}_parallel_bench}
\end{figure}
"""

PARALLEL_BENCH_MPL_SUBSECTION_TEMPLATE = r"""\subsection{\texttt{parallel-ml-bench}: MPL vs MPL (${test_type})}

\begin{figure}[H]
  \centering
  \begin{subfigure}[b]{0.48\textwidth}
    \centering
    \includegraphics[width=\textwidth]{${t}_parallel_bench_run_mpl_vs_mpl.pdf}
    \caption{Run time}
    \label{fig:${t}_parallel_bench_run_mpl_vs_mpl}
  \end{subfigure}
  \hfill
  \begin{subfigure}[b]{0.48\textwidth}
    \centering
    \includegraphics[width=\textwidth]{${t}_parallel_bench_size_mpl_vs_mpl.pdf}
    \caption{Binary size}
    \label{fig:${t}_parallel_bench_size_mpl_vs_mpl}
  \end{subfigure}
  \caption{${caption}}
  \label{fig:${t}_parallel_bench_mpl}
\end{figure}

\begin{figure}[H]
  \centering
  \includegraphics[width=\textwidth,height=0.88\textheight,keepaspectratio]{${t}_parallel_bench_run_mpl_vs_mpl_geomean.pdf}
  \caption{${caption}}
  \label{fig:${t}_parallel_bench_mpl_geomean}
\end{figure}

\begin{figure}[H]
  \centering
  \includegraphics[width=\textwidth,height=0.88\textheight,keepaspectratio]{${t}_parallel_bench_run_mpl_vs_mpl_trellis.pdf}
  \caption{${caption}}
  \label{fig:${t}_parallel_bench_mpl_trellis}
\end{figure}
"""

MLTON_TABLES_TEMPLATE = r"""\subsubsection{MLton Benchmarks (${test_type})}

\paragraph*{Run time}
\importcsv{${t}_mlton_run_mlton_vs_mlton.csv}

\paragraph*{Compile time}
\importcsv{${t}_mlton_compile_mlton_vs_mlton.csv}

\paragraph*{Binary size}
\importcsv{${t}_mlton_size_mlton_vs_mlton.csv}
"""

PARALLEL_BENCH_MLTON_TABLES_TEMPLATE = r"""\subsubsection{\texttt{parallel-ml-bench}: MLton vs MLton (${test_type})}

\paragraph*{Run time}
\importcsv{${t}_parallel_bench_run_mlton_vs_mlton.csv}

\paragraph*{Binary size}
\importcsv{${t}_parallel_bench_size_mlton_vs_mlton.csv}
"""

PARALLEL_BENCH_MPL_TABLES_TEMPLATE = r"""\subsubsection{\texttt{parallel-ml-bench}: MPL vs MPL (${test_type})}

\paragraph*{Run time}
\importcsv{${t}_parallel_bench_run_mpl_vs_mpl.csv}

\paragraph*{Binary size}
\importcsv{${t}_parallel_bench_size_mpl_vs_mpl.csv}
"""

TRIAL_SCATTER_SUBSECTION_TEMPLATE = r"""\subsection{${bench_display} (${context_desc})}

\begin{figure}[H]
  \centering
  \includegraphics[width=\textwidth,keepaspectratio]{${out_filename}.pdf}
  \caption{${caption}}
  \label{fig:${out_filename}}
\end{figure}
"""

TRIAL_SCATTER_TABLES_TEMPLATE = r"""\subsubsection{${bench_display} (${context_desc})}

\importcsv{${out_filename}.csv}
"""

COMPARE_GEOMEANS_SUBSECTION_TEMPLATE = r"""\subsection{${name_display}}

\begin{figure}[H]
  \centering
  \includegraphics[width=\textwidth,keepaspectratio]{${out_filename}.pdf}
  \caption{${caption}}
  \label{fig:${out_filename}}
\end{figure}
"""

COMPARE_SERIES_SUBSECTION_TEMPLATE = COMPARE_GEOMEANS_SUBSECTION_TEMPLATE

COMPARE_GEOMEANS_TABLES_TEMPLATE = r"""\subsubsection{${name_display}}

\importcsv{${out_filename}.csv}
"""

COMPARE_SERIES_TABLES_TEMPLATE = COMPARE_GEOMEANS_TABLES_TEMPLATE

COMPARE_BAR_CHARTS_SUBSECTION_TEMPLATE = COMPARE_GEOMEANS_SUBSECTION_TEMPLATE

COMPARE_BAR_CHARTS_TABLES_TEMPLATE = COMPARE_GEOMEANS_TABLES_TEMPLATE


def format_caption(base_caption: str, data_file: str) -> str:
    return fr'{base_caption} Data: \protect\nolinkurl{{{data_file}}}. <0\% represents an improvement, >0\% represents a regression.'


def render_mlton_subsection(t: str, data_file: str) -> str:
    test_type = SECTION_TITLES.get(t, f"{t.replace('_', ' ').title()} Flattening")
    t_escaped = t.replace('_', r'\_')
    base_cap = MLTON_CAPTIONS.get(t, fr"Relative performance for \texttt{{{t_escaped}}} on the MLton benchmark suite.")
    cap = format_caption(base_cap, data_file)
    return Template(MLTON_SUBSECTION_TEMPLATE).substitute(t=t, test_type=test_type, caption=cap)


def render_parallel_bench_mlton_subsection(t: str, data_file: str) -> str:
    test_type = SECTION_TITLES.get(t, f"{t.replace('_', ' ').title()} Flattening")
    t_escaped = t.replace('_', r'\_')
    base_cap = PARALLEL_MLTON_CAPTIONS.get(t, fr"Relative performance for \texttt{{{t_escaped}}} on the \texttt{{parallel-ml-bench}} benchmark suite.")
    cap = format_caption(base_cap, data_file)
    return Template(PARALLEL_BENCH_MLTON_SUBSECTION_TEMPLATE).substitute(t=t, test_type=test_type, caption=cap)


def render_parallel_bench_mpl_subsection(t: str, data_file: str) -> str:
    test_type = SECTION_TITLES.get(t, f"{t.replace('_', ' ').title()} Flattening")
    t_escaped = t.replace('_', r'\_')
    base_cap = PARALLEL_MPL_CAPTIONS.get(t, fr"Relative performance for \texttt{{{t_escaped}}} on the \texttt{{parallel-ml-bench}} benchmark suite, for the MPL compiler, at a variety of core counts.")
    cap = format_caption(base_cap, data_file)
    return Template(PARALLEL_BENCH_MPL_SUBSECTION_TEMPLATE).substitute(t=t, test_type=test_type, caption=cap)


def render_mlton_tables_subsection(t: str) -> str:
    test_type = SECTION_TITLES.get(t, f"{t.replace('_', ' ').title()} Flattening")
    return Template(MLTON_TABLES_TEMPLATE).substitute(t=t, test_type=test_type)


def render_parallel_bench_mlton_tables_subsection(t: str) -> str:
    test_type = SECTION_TITLES.get(t, f"{t.replace('_', ' ').title()} Flattening")
    return Template(PARALLEL_BENCH_MLTON_TABLES_TEMPLATE).substitute(t=t, test_type=test_type)


def render_parallel_bench_mpl_tables_subsection(t: str) -> str:
    test_type = SECTION_TITLES.get(t, f"{t.replace('_', ' ').title()} Flattening")
    return Template(PARALLEL_BENCH_MPL_TABLES_TEMPLATE).substitute(t=t, test_type=test_type)


def render_trial_scatter_subsection(out_filename: str, bench: str, data_file: str, compiler: str = 'mlton', suite: str = 'parallel_bench', exp_type: str = 'tuple') -> str:
    bench_escaped = bench.replace('_', r'\_')
    bench_display = fr"\texttt{{{bench_escaped}}}"
    test_type = SECTION_TITLES.get(exp_type, f"{exp_type.replace('_', ' ').title()} Flattening")
    suite_name = r'\texttt{parallel-ml-bench}' if suite == 'parallel_bench' else suite
    compiler_display = 'MLton' if compiler.lower() == 'mlton' else ('MPL' if compiler.lower() == 'mpl' else compiler.capitalize())
    context_desc = fr'{suite_name}: {compiler_display} ({test_type})' if compiler else f'{suite_name} ({test_type})'
    caption = fr'Per-trial execution times for \texttt{{{bench_escaped}}} on the {suite_name} benchmark suite. Data: \protect\nolinkurl{{{data_file}}}.'
    return Template(TRIAL_SCATTER_SUBSECTION_TEMPLATE).substitute(
        bench_display=bench_display,
        context_desc=context_desc,
        out_filename=out_filename,
        caption=caption,
    )


def render_trial_scatter_tables_subsection(out_filename: str, bench: str, compiler: str = 'mlton', suite: str = 'parallel_bench', exp_type: str = 'tuple') -> str:
    bench_escaped = bench.replace('_', r'\_')
    bench_display = fr"\texttt{{{bench_escaped}}}"
    test_type = SECTION_TITLES.get(exp_type, f"{exp_type.replace('_', ' ').title()} Flattening")
    suite_name = r'\texttt{parallel-ml-bench}' if suite == 'parallel_bench' else suite
    compiler_display = 'MLton' if compiler.lower() == 'mlton' else ('MPL' if compiler.lower() == 'mpl' else compiler.capitalize())
    context_desc = fr'{suite_name}: {compiler_display} ({test_type})' if compiler else f'{suite_name} ({test_type})'
    return Template(TRIAL_SCATTER_TABLES_TEMPLATE).substitute(
        bench_display=bench_display,
        context_desc=context_desc,
        out_filename=out_filename,
    )


def render_compare_series_subsection(name: str, title: str = '', series_paths: list = None, series_type: str = 'geomeans') -> str:
    name_display = title if title else name.replace('_', ' ').title()
    name_escaped = name.replace('_', r'\_')
    stype_escaped = series_type.replace('_', r'\_')
    is_geomean = series_type in ('geomean', 'geomeans')
    if is_geomean:
        metric_str = "geometric mean speedups"
    else:
        metric_str = fr"\texttt{{{stype_escaped}}} speedups"

    if series_paths:
        paths_str = ', '.join([fr'\protect\nolinkurl{{{p}}}' for p in series_paths])
        caption = fr'Comparison of {metric_str} across core counts for \texttt{{{name_escaped}}}. Data: {paths_str}. <0\% represents an improvement, >0\% represents a regression.'
    else:
        caption = fr'Comparison of {metric_str} across core counts for \texttt{{{name_escaped}}}. <0\% represents an improvement, >0\% represents a regression.'
    return Template(COMPARE_SERIES_SUBSECTION_TEMPLATE).substitute(
        name_display=name_display,
        out_filename=name,
        caption=caption,
    )


def render_compare_series_tables_subsection(name: str, title: str = '') -> str:
    name_display = title if title else name.replace('_', ' ').title()
    return Template(COMPARE_SERIES_TABLES_TEMPLATE).substitute(
        name_display=name_display,
        out_filename=name,
    )


def render_compare_geomeans_subsection(name: str, title: str = '', series_paths: list = None) -> str:
    return render_compare_series_subsection(name=name, title=title, series_paths=series_paths, series_type='geomeans')


def render_compare_geomeans_tables_subsection(name: str, title: str = '') -> str:
    return render_compare_series_tables_subsection(name=name, title=title)


def render_compare_bar_charts_subsection(name: str, title: str = '', series_paths: list = None, suite: str = None) -> str:
    name_display = title if title else name.replace('_', ' ').title()
    name_escaped = name.replace('_', r'\_')
    if suite == 'parallel_bench':
        suite_desc = r' on the \texttt{parallel-ml-bench} benchmark suite'
    elif suite == 'mlton':
        suite_desc = ' on the MLton benchmark suite'
    elif suite:
        suite_desc = fr' on the {suite} benchmark suite'
    else:
        suite_desc = ''

    if series_paths:
        paths_str = ', '.join([fr'\protect\nolinkurl{{{p}}}' for p in series_paths])
        caption = fr'Comparison of benchmark performance for \texttt{{{name_escaped}}}{suite_desc}. Data: {paths_str}. <0\% represents an improvement, >0\% represents a regression.'
    else:
        caption = fr'Comparison of benchmark performance for \texttt{{{name_escaped}}}{suite_desc}. <0\% represents an improvement, >0\% represents a regression.'
    return Template(COMPARE_BAR_CHARTS_SUBSECTION_TEMPLATE).substitute(
        name_display=name_display,
        out_filename=name,
        caption=caption,
    )


def render_compare_bar_charts_tables_subsection(name: str, title: str = '', suite: str = None) -> str:
    name_display = title if title else name.replace('_', ' ').title()
    return Template(COMPARE_BAR_CHARTS_TABLES_TEMPLATE).substitute(
        name_display=name_display,
        out_filename=name,
    )


render_compare_bars_subsection = render_compare_bar_charts_subsection
render_compare_bars_tables_subsection = render_compare_bar_charts_tables_subsection


