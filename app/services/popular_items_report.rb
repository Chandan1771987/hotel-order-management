class PopularItemsReport
  MIN_SALES_FOR_TREND = 5
  TREND_PERCENT = 25

  Row = Struct.new(:item, :orders, :quantity, :sales, :previous_quantity) do
    def change
      return if previous_quantity.zero?

      ((quantity - previous_quantity) * 100.0 / previous_quantity).round
    end

    def trend
      return if [quantity, previous_quantity].max < MIN_SALES_FOR_TREND
      return :growing if change.nil? || change >= TREND_PERCENT

      :slipping if change <= -TREND_PERCENT
    end
  end

  def initialize(sales_report)
    @report = sales_report
  end

  def rows
    @rows ||= begin
      current = totals(@report)
      previous = totals(@report.previous)
      MenuItem.all.map do |item|
        orders, quantity, sales = current.fetch(item.id, [0, 0, 0])
        Row.new(item, orders, quantity, sales, previous.fetch(item.id, [0, 0, 0])[1])
      end.sort_by { |row| [-row.quantity, -row.sales, row.item.name] }
    end
  end

  def sold
    rows.select { |row| row.quantity.positive? }
  end

  def growing
    rows.select { |row| row.trend == :growing }
  end

  def slipping
    rows.select { |row| row.trend == :slipping }
  end

  def not_selling
    rows.select { |row| row.quantity.zero? && row.item.available? && row.item.created_at.to_date <= @report.from }
  end

  def growing_but_unavailable
    growing.reject { |row| row.item.available? }
  end

  private

  def totals(report)
    report.orders.group(:menu_item_id)
          .pluck(:menu_item_id, Arel.sql('COUNT(*)'), Arel.sql('SUM(quantity)'), Arel.sql('SUM(quantity * unit_price)'))
          .map { |id, orders, quantity, sales| [id, [orders, quantity.to_i, sales || 0]] }.to_h
  end
end
