class SalesReport
  Sale = Struct.new(:created_at, :quantity, :unit_price, :order_type, :category, :paid) do
    def amount
      unit_price * quantity
    end
  end

  Summary = Struct.new(:orders, :items, :sales, :collected) do
    def outstanding
      sales - collected
    end

    def average_order
      orders.zero? ? 0 : sales / orders
    end
  end

  PAID_SQL = <<~SQL.squish
    EXISTS (SELECT 1 FROM order_payment_infos
            WHERE order_payment_infos.order_id = orders.id AND order_payment_infos.status = 'paid')
  SQL

  attr_reader :from, :to

  def initialize(from:, to:)
    @from = from
    @to = to
  end

  def self.for_day(date)
    new(from: date, to: date)
  end

  def days
    (to - from).to_i + 1
  end

  def previous
    @previous ||= self.class.new(from: from - days, to: from - 1)
  end

  def orders
    Order.not_cancelled.where(created_at: from.in_time_zone.beginning_of_day..to.in_time_zone.end_of_day)
  end

  def summary
    @summary ||= summarise(sales)
  end

  def daily
    by_date = sales.group_by { |sale| sale.created_at.to_date }
    (from..to).map { |date| [date, summarise(by_date.fetch(date, []))] }
  end

  private

  def sales
    @sales ||= orders.left_joins(:menu_item).pluck(
      'orders.created_at', 'orders.quantity', 'orders.unit_price', 'orders.order_placed_type',
      'menu_items.category', Arel.sql(PAID_SQL)
    ).map do |created_at, quantity, unit_price, order_type, category, paid|
      Sale.new(created_at.in_time_zone, quantity.to_i, unit_price, order_type, category, paid == 1)
    end
  end

  def summarise(rows)
    Summary.new(rows.size, rows.sum(&:quantity), rows.sum(&:amount), rows.select(&:paid).sum(&:amount))
  end
end
