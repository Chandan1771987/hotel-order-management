module AdminHelper
  def admin_nav_link(label, path)
    link_to label, path, class: "item #{'active' if current_page?(path)}"
  end

  def percent_change(current, previous)
    return if previous.to_d.zero?

    ((current - previous) * 100 / previous.to_d).round
  end

  def change_label(current, previous, period)
    change = percent_change(current, previous)
    return "Nothing to compare with #{period}" if change.nil?
    return "Same as #{period}" if change.zero?

    "#{change.positive? ? '▲' : '▼'} #{change.abs}% vs #{period}"
  end

  def chart(title:, height: 260, **spec)
    tag.div(style: "position: relative; height: #{height}px") do
      tag.canvas(title, role: 'img', 'aria-label': title, data: { chart: spec.to_json })
    end
  end

  def item_change_label(row)
    return 'New sales' if row.previous_quantity.zero? && row.quantity.positive?
    return '–' if row.change.nil?
    return 'Same' if row.change.zero?

    "#{row.change.positive? ? '▲' : '▼'} #{row.change.abs}%"
  end

  def hour_label(hour)
    Time.utc(2000, 1, 1, hour).strftime('%-l %p')
  end
end
