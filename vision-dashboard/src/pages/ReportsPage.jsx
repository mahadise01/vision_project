import { useState, useMemo, useEffect } from 'react'
import Plot from 'react-plotly.js'
import { format, parseISO, isWithinInterval } from 'date-fns'
import axios from 'axios'
import Select from 'react-select'
import { Transition } from '@headlessui/react'
import {
  ChartBarIcon,
  HomeIcon,
  CameraIcon,
  TableCellsIcon,
  Bars3Icon,
  XMarkIcon,
} from '@heroicons/react/24/outline'



function Sidebar({ isOpen, setIsOpen }) {
  const location = useLocation();
  const navigation = [
    { name: 'Dashboard', icon: HomeIcon, path: '/' },
    { name: 'Analytics', icon: ChartBarIcon, path: '/analytics' },
    { name: 'Cameras', icon: CameraIcon, path: '/cameras' },
    { name: 'Reports', icon: TableCellsIcon, path: '/reports' },
  ].map(item => ({
    ...item,
    current: location.pathname === item.path
  }))

  return (
    <>
      <Transition
        show={isOpen}
        enter="transition-opacity duration-300"
        enterFrom="opacity-0"
        enterTo="opacity-100"
        leave="transition-opacity duration-300"
        leaveFrom="opacity-100"
        leaveTo="opacity-0"
      >
        <div 
          className="fixed inset-0 bg-gray-900/50 z-40"
          onClick={() => setIsOpen(false)}
        />
      </Transition>

      <Transition
        show={isOpen}
        enter="transition-transform duration-300 ease-in-out"
        enterFrom="-translate-x-full"
        enterTo="translate-x-0"
        leave="transition-transform duration-300 ease-in-out"
        leaveFrom="translate-x-0"
        leaveTo="-translate-x-full"
        className="fixed inset-y-0 left-0 w-64 bg-white shadow-xl z-50"
      >
        <div className="flex items-center justify-between h-16 px-4 border-b border-gray-200">
          <h2 className="text-xl font-semibold text-gray-800">Vision Dashboard</h2>
          <button
            onClick={() => setIsOpen(false)}
            className="p-2 rounded-md hover:bg-gray-100"
          >
            <XMarkIcon className="w-5 h-5" />
          </button>
        </div>
        <nav className="mt-4">
          {navigation.map((item) => (
            <Link
              key={item.name}
              to={item.path}
              onClick={() => setIsOpen(false)}
              className={`flex items-center px-4 py-3 text-gray-700 hover:bg-gray-100 ${
                item.current ? 'bg-blue-50 text-blue-700' : ''
              }`}
            >
              <item.icon className="w-5 h-5 mr-3" />
              {item.name}
            </Link>
          ))}
        </nav>
      </Transition>
    </>
  )
}


// Main Dashboard Component
function ReportsPage() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [startDate, setStartDate] = useState('');
  const [startTime, setStartTime] = useState('');
  const [endDate, setEndDate] = useState('');
  const [endTime, setEndTime] = useState('');
  const [data, setData] = useState([]);

  // Fetch data from API
  const fetchData = async () => {
    try {
      const [dataResponse] = await Promise.all([
        axios.get('/api/tracker')
      ])
      setData(dataResponse.data)
      
    } catch (error) {
      console.error('Error fetching data:', error)
    }
  }

  // Initial fetch and set up polling
  useEffect(() => {
    fetchData()
    
    const interval = setInterval(fetchData, 60000) // Poll every minute
    return () => clearInterval(interval)
  }, [])

  // Filter data based on selected cameras and date range
  const filteredData = useMemo(() => {
    let filtered = [...data]

    // Filter by date range
    if (startDate && startTime && endDate && endTime) {
      const startDateTime = new Date(`${startDate}T${startTime}`)
      const endDateTime = new Date(`${endDate}T${endTime}`)

      filtered = filtered.filter((item) => {
        const itemDate = new Date(item.datetime)
        return isWithinInterval(itemDate, {
          start: startDateTime,
          end: endDateTime,
        })
      })
    }

    return filtered
  }, [data, startDate, startTime, endDate, endTime])

  // Prepare data for Plotly
  const plotData = useMemo(() => {
    const sources = [...new Set(filteredData.map((item) => item.source))]
    return sources.map((source) => {
      const sourceData = filteredData.filter((item) => item.source === source)

    // Count occurrences of each event_type for this source
    const eventTypeCounts = sourceData.reduce((acc, item) => {
      acc[item.event_type] = (acc[item.event_type] || 0) + 1;
      return acc;
    }, {});

    const x = Object.keys(eventTypeCounts); // Event types
    const y = Object.values(eventTypeCounts); // Count of each

    const colors = {
      sourceA: 'crimson',
      sourceB: 'steelblue',
      sourceC: 'seagreen',
      // …etc
    };

      return {
        x: x,
        y: y,
        type: 'bar',
        name: source,
        fill: 'tonexty',
        barmode: 'group',
        hovertemplate:
          '<b>%{x}</b><br>' + 'Count: %{y}<extra></extra>',
        text: Array(sourceData.length).fill(source)
        
      }
    })
  }, [filteredData])

  const plotLayout = {
    autosize: true,
    margin: { l: 50, r: 20, t: 30, b: 50 },
    xaxis: {
      title: 'Time',
      showgrid: true,
      gridcolor: 'rgba(0,0,0,0.05)',
      zeroline: false,
    },
    yaxis: {
      title: 'Count',
      showgrid: true,
      gridcolor: 'rgba(0, 0, 0, 0.05)',
      zeroline: false,
    },
    barmode: 'group',
    showlegend: true,
    legend: {
      orientation: 'h',
      yanchor: 'bottom',
      y: -0.2,
      xanchor: 'center',
      x: 0.5,
    },
    plot_bgcolor: 'white',
    paper_bgcolor: 'white',
    hovermode: 'x unified',
    font: {
      family: 'system-ui, -apple-system, sans-serif',
    },
  }

  return (
    <div className="min-h-screen bg-gray-50">
      
      {/* Main content */}
      <div className="min-h-screen lg:ml-0 transition-all duration-300">
        {/* Header */}
        <div className="bg-white border-b border-gray-200 sticky top-0 z-30">
          <div className="px-4 sm:px-6 lg:px-8">
            <div className="flex items-center justify-between h-16">
              <button
                onClick={() => setSidebarOpen(true)}
                className="p-2 rounded-md hover:bg-gray-100"
              >
                <Bars3Icon className="w-6 h-6" />
              </button>
              <h1 className="text-xl font-semibold text-gray-900">
                Computer Vision Dashboard
              </h1>
              <div className="w-6" /> {/* Spacer for alignment */}
            </div>
          </div>
        </div>

        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
         

          {/* Controls */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8 mb-8">
           
            {/* Right Column - Summary */}
            <div className="space-y-6">
              <div className="bg-white p-6 rounded-lg shadow border border-gray-200">
                <h2 className="text-lg font-semibold text-gray-900 mb-4">
                  Summary
                </h2>
                <div className="space-y-4">
                  <div className="p-4 bg-blue-50 rounded-lg">
                    <p className="text-sm font-medium text-gray-500">Total Detections</p>
                    <p className="text-2xl font-semibold text-gray-900">
                      {filteredData.length.toLocaleString()}
                    </p>
                  </div>
                  <div className="p-4 bg-green-50 rounded-lg">
                    <p className="text-sm font-medium text-gray-500">Unique Objects</p>
                    <p className="text-2xl font-semibold text-gray-900">
                      {new Set(filteredData.map(item => item.object_id)).size}
                    </p>
                  </div>
                </div>
              </div>
            </div>

            {/* Time Range */}
            <div className="lg:col-span-2 bg-white p-6 rounded-lg shadow-lg border border-gray-100">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">
                Time Range
              </h2>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Start Date
                  </label>
                  <input
                    type="date"
                    value={startDate}
                    onChange={(e) => setStartDate(e.target.value)}
                    className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-300 focus:ring focus:ring-blue-200 focus:ring-opacity-50"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Start Time
                  </label>
                  <input
                    type="time"
                    value={startTime}
                    onChange={(e) => setStartTime(e.target.value)}
                    className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-300 focus:ring focus:ring-blue-200 focus:ring-opacity-50"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    End Date
                  </label>
                  <input
                    type="date"
                    value={endDate}
                    onChange={(e) => setEndDate(e.target.value)}
                    className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-300 focus:ring focus:ring-blue-200 focus:ring-opacity-50"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    End Time
                  </label>
                  <input
                    type="time"
                    value={endTime}
                    onChange={(e) => setEndTime(e.target.value)}
                    className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-300 focus:ring focus:ring-blue-200 focus:ring-opacity-50"
                  />
                </div>
              </div>
            </div>
          </div>

          {/* Chart */}
          <div className="bg-white p-6 rounded-lg shadow-lg border border-gray-100 mb-8">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">
              Detection Trends
            </h2>
            <div className="h-[400px] w-full">
              <Plot
                data={plotData}
                layout={plotLayout}
                config={{
                  responsive: true,
                  displayModeBar: true,
                  displaylogo: false,
                  modeBarButtonsToRemove: [
                    'select2d',
                    'lasso2d',
                    'autoScale2d',
                  ],
                }}
                style={{ width: '100%', height: '100%' }}
                useResizeHandler={true}
              />
            </div>
          </div>

          {/* Table */}
          <div className="bg-white rounded-lg shadow-lg border border-gray-100 overflow-hidden">
            <div className="p-6 border-b border-gray-100">
              <h2 className="text-lg font-semibold text-gray-900">
                Tracking Logs
              </h2>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      ID
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Object ID
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Event Type
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Date/Time
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                  {filteredData.map((item) => (
                    <tr key={item.id} className="hover:bg-gray-50">
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                        {item.id}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900 font-medium">
                        {item.object_id}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                        {item.event_type}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                        {format(new Date(item.datetime), 'dd.MM.yyyy h:mm a')}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default ReportsPage
