import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts';

export default function ResultChart({ bullish, bearish }) {
  // Format data for Recharts
  const data = [
    { name: 'Bullish', value: bullish, color: '#10b981' }, // Tailwind emerald-500
    { name: 'Bearish', value: bearish, color: '#ef4444' }  // Tailwind red-500
  ];

  return (
    <div className="w-full h-72 flex items-center justify-center bg-slate-950/50 rounded-2xl p-6 border border-slate-800">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 20, right: 20, left: -20, bottom: 0 }}>
          {/* X-Axis: Bullish / Bearish */}
          <XAxis 
            dataKey="name" 
            stroke="#94a3b8" 
            fontSize={14} 
            tickLine={false} 
            axisLine={false} 
            fontWeight={500}
          />
          
          {/* Y-Axis: strength (0–100) */}
          <YAxis 
            stroke="#475569" 
            fontSize={12} 
            tickLine={false} 
            axisLine={false} 
            domain={[0, 100]} 
            ticks={[0, 25, 50, 75, 100]}
          />
          
          <Tooltip 
            cursor={{ fill: '#1e293b', opacity: 0.4 }}
            contentStyle={{ backgroundColor: '#0f172a', border: '1px solid #1e293b', borderRadius: '12px', color: '#f1f5f9' }}
            itemStyle={{ fontWeight: 'bold' }}
            formatter={(value) => [`${value}%`, 'Strength']}
          />
          
          {/* Two Bars */}
          <Bar dataKey="value" radius={[8, 8, 0, 0]} barSize={80} animationDuration={1500}>
            {data.map((entry, index) => (
              <Cell key={`cell-${index}`} fill={entry.color} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
