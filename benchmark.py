"""Run independent seeds to report sensitivity, without reusing their test data for training."""
from studio.sim import experiment
from studio.review import write
from statistics import mean
def run(first=41,count=20):
    rows=[]
    for seed in range(first,first+count):
        exp=experiment(seed=seed)
        rows.append(dict(seed=seed,control=exp['before'],trained=exp['after']))
    summary={}
    for key in ('pair','style','lead'):
        start=[r['control'][key] for r in rows]
        end=[r['trained'][key] for r in rows]
        summary[key]=dict(control=round(mean(start),2),trained=round(mean(end),2),
                          better=sum(y>x for x,y in zip(start,end)),flat=sum(y==x for x,y in zip(start,end)),
                          worse=sum(y<x for x,y in zip(start,end)))
    write('demo/benchmark.json',dict(summary=summary,runs=rows))
    print(summary)
if __name__=='__main__':run()
