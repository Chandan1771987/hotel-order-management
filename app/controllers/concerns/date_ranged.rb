module DateRanged
  extend ActiveSupport::Concern

  DEFAULT_DAYS = 30
  MAX_DAYS = 366

  private

  def load_report
    today = Time.zone.today
    to = parse_date(params[:to]) || today
    from = parse_date(params[:from]) || to - (DEFAULT_DAYS - 1)
    from, to = to, from if from > to
    from = [from, to - (MAX_DAYS - 1)].max
    @report = SalesReport.new(from: from, to: to)
  end

  def parse_date(value)
    Date.iso8601(value.to_s)
  rescue ArgumentError
    nil
  end
end
