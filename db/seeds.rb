# Demo data for local use. It only runs in development.
return puts('Demo data is only for development.') unless Rails.env.development?

password = ENV['ADMIN_PASSWORD'].presence
email = ENV.fetch('ADMIN_EMAIL', 'admin@example.com')
unless User.exists?(email: email)
  password ||= SecureRandom.alphanumeric(16).tap { |generated| puts "Password for #{email}: #{generated}" }
  User.create!(email: email, password: password, role: User::ADMIN, approved_at: Time.current)
end

return puts('Orders already exist, so no demo orders were added.') if Order.exists?

random = Random.new(2020)
menu = [
  ['Masala Dosa', 70, 'Breakfast', 9], ['Idli Sambar', 40, 'Breakfast', 7], ['Poori Bhaji', 60, 'Breakfast', 3],
  ['Veg Thali', 150, 'Lunch', 6], ['Chicken Biryani', 220, 'Lunch', 8], ['Curd Rice', 80, 'Lunch', 2],
  ['Paneer Butter Masala', 210, 'Dinner', 5], ['Butter Naan', 35, 'Dinner', 7], ['Fish Curry', 260, 'Dinner', 0],
  ['Filter Coffee', 25, 'Drinks', 9], ['Fresh Lime Soda', 45, 'Drinks', 3]
].map do |name, price, category, weight|
  [MenuItem.create!(name: name, price: price, category: category, created_at: 90.days.ago), weight]
end
hours = { 'Breakfast' => 7..11, 'Lunch' => 12..15, 'Dinner' => 19..22, 'Drinks' => 8..21 }
names = %w[Asha Ravi Meena Kiran Divya Arjun]

59.downto(0) do |days_ago|
  date = Time.zone.today - days_ago
  menu.each do |item, weight|
    popularity = item.name == 'Chicken Biryani' && days_ago < 30 ? weight * 2 : weight
    popularity = weight / 3 if item.name == 'Poori Bhaji' && days_ago < 30
    random.rand(0..popularity).fdiv(2).ceil.times do
      placed_at = date.in_time_zone.change(hour: random.rand(hours[item.category]), min: random.rand(60))
      next if placed_at.future?

      order = Order.create_order(params: {
        menu_item_id: item.id, quantity: random.rand(1..3), name: names.sample(random: random),
        order_placed_type: Order::PLACED_TYPES.sample(random: random)
      }.with_indifferent_access)
      recent = placed_at > 2.hours.ago
      status = recent ? Order::OPEN_STATUSES.sample(random: random) : (random.rand < 0.04 ? Order::CANCELLED : Order::COMPLETED)
      order.update_columns(created_at: placed_at, status: status)
      order.payment_info.update!(status: OrderPaymentInfo::PAID) if status == Order::COMPLETED && random.rand < 0.93
      order.delivery_info.update!(status: OrderDeliveryInfo::DELIVERED) if status == Order::COMPLETED
    end
  end
end

puts "Added #{MenuItem.count} menu items and #{Order.count} orders."
