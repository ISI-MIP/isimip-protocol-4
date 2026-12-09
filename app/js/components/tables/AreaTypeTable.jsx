import React from 'react'
import PropTypes from 'prop-types'
import ReactMarkdown from 'react-markdown'

import { filterRows } from '../../utils/filter'

const AreaTypeTable = function({ config, caption, rows }) {
  return (
    <table className="table table-bordered table-fixed">
      <caption>
        <ReactMarkdown components={{p: 'span'}}>{caption}</ReactMarkdown>
      </caption>
      <thead className="table-dark">
        <tr>
          <th style={{width: '40%'}}>NetCDF header</th>
          <th style={{width: '60%'}}>Description</th>
        </tr>
      </thead>
      <tbody>
        {
          filterRows(config, rows).map((row, index) => {
            return (
              <tr key={index}>
                <td><code>{row.header}</code></td>
                <td>
                  <ReactMarkdown>{row.description}</ReactMarkdown>
                </td>
              </tr>
            )
          })
        }
      </tbody>
    </table>
  )
}

AreaTypeTable.propTypes = {
  config: PropTypes.object.isRequired,
  caption: PropTypes.string.isRequired,
  rows: PropTypes.array.isRequired
}

export default AreaTypeTable
